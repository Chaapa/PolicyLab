"""Individual learning, work and competition. No probabilities are empirical estimates.

Opening traits and peer links depend only on the population seed. A separate set
of keyed draws can be changed without resampling the people or market shocks.
Probabilities and draws in the event journal are in basis points.
"""
import numpy as np
import pandas as pd

from .markets import Random, total_by

SETTINGS = {
    "agent_model": (0, 1), "practice_access": (0, 100), "learning_chance": (0, 95),
    "contact_chance": (0, 95), "task_chance": (0, 95), "review_access": (0, 100),
    "promotion_chance": (0, 95), "agent_draw": (0, 999999),
    "training_years": (0, 10), "habit_strength": (0, 100), "balanced": (0, 1),
}
GOALS = ("Mastery", "Advancement", "Stability", "Cooperation")
MAX_LEVEL = 4
RAISE_BP = 400


def chance(base, *modifiers):
    """0 switches off a check. Positive bases leave room for both outcomes."""
    value = sum(modifiers, base * 100)
    return np.clip(value, 100, 9500) if base else np.zeros_like(value)


def promotion_probability(base, craft, teamwork, experience, streak, level, stretch):
    return chance(base, 42*(craft-50), 18*(teamwork-50), 20*np.minimum(experience, 36),
                  150*np.minimum(streak, 4), 450*stretch, -450*level)


def links(person, group, rng):
    """One stable contact in a shuffled local circle. Singletons have no contact."""
    order = np.lexsort((person, rng.get(person, "peer order", 2**32), group))
    _, starts, counts = np.unique(group[order], return_index=True, return_counts=True)
    peer = np.full(len(person), -1, dtype=np.int64)
    for start, n in zip(starts, counts):
        if n > 1:
            circle = order[start:start+n]
            peer[circle] = np.roll(circle, -1)
    return peer


def allocate_reviews(employer, passed, slots, tie, person):
    """Random tie-break per employer among people who passed a promotion check."""
    position = np.zeros(len(employer), dtype=np.int64)
    ids = np.flatnonzero(passed)
    if len(ids):
        ranked = ids[np.lexsort((person[ids], tie[ids], employer[ids]))]
        firms = employer[ranked]
        pos = np.arange(len(ids))
        first = np.maximum.accumulate(np.where(np.r_[True, firms[1:] != firms[:-1]], pos, 0))
        position[ranked] = pos-first+1
    return passed & (position <= slots[employer]), position


class PersonalAgents:
    def __init__(self, h, population, cfg):
        rng = Random(cfg.seed, 0)
        self.id = ids = population.person.to_numpy()
        self.home = home = population.home.to_numpy()-1
        self.focal = focal = population.focal.to_numpy()
        self.adult = ~population.child.to_numpy()
        self.worker = worker = np.flatnonzero(focal)
        self.worker_home = home[worker]
        if not np.array_equal(self.worker_home, np.flatnonzero(h.worker)):
            raise ValueError("A local labor account needs one focal adult")
        # No demographic attribute enters a skill or a success check.
        self.craft = 10 + rng.get(ids, "initial craft", 81)
        self.team = 10 + rng.get(ids, "initial teamwork", 81)
        self.aptitude = rng.get(ids, "learning aptitude", 101)
        self.initiative = rng.get(ids, "initiative", 101)
        self.goal = rng.get(ids, "personal goal", len(GOALS))
        self.experience = focal * rng.get(ids, "prior experience", 25)
        self.habit = rng.get(ids, "preference for routine", 101)
        population["routine"] = self.habit
        population["prior_craft"] = self.craft
        population["prior_team"] = self.team
        population["prior_experience"] = self.experience
        self.prepare(cfg.seed, cfg.training_years)
        self.level = ids*0
        self.streak = ids*0
        # A worker's contact is in the same labor market. Other circles use
        # the district, keeping young learners and other adults separate.
        group = np.where(focal, h.market[home], (int(h.region.max())+1)*4 + h.region[home]*2 + self.adult)
        self.peer = links(ids, group, rng)
        population["goal"] = np.asarray(GOALS)[self.goal]
        for name, value in (("initial_craft", self.craft), ("initial_team", self.team),
                            ("aptitude", self.aptitude), ("initiative", self.initiative),
                            ("initial_experience", self.experience),
                            ("contact", np.where(self.peer >= 0, ids[self.peer], 0))):
            population[name] = value
        self.records = None

    def topic(self):
        team = (self.team-12*(self.goal == 3) < self.craft-12*(self.goal == 0))
        return np.where(self.craft >= 100, True, np.where(self.team >= 100, False, team))

    def prepare(self, seed, years):
        """Skill history only. Today's laws, chance controls and personal draw cannot alter it."""
        for i in range(12*years):
            rng = Random(seed, 1+i%12, 2026-years+i//12)
            team = self.topic()
            skill = np.where(team, self.team, self.craft)
            time = rng.get(self.id, "prior training time", 10000) < 6000
            odds = chance(50, 45*(self.aptitude-50), 25*(50-skill), 600*(self.goal == 0))
            learned = time & (rng.get(self.id, "prior learning", 10000) < odds)
            self.craft = np.minimum(100, self.craft + 3*(learned & ~team))
            self.team = np.minimum(100, self.team + 3*(learned & team))
            self.experience += self.focal & (rng.get(self.id, "prior work", 10000) < 7000)

    def homes(self, values, missing=0):
        """Map one value for each focal worker to the household labor account."""
        result = np.full(self.n, missing, dtype=values.dtype)
        result[self.worker_home] = values
        return result

    def begin(self, world, cfg, rng):
        h = world.h
        self.n = len(h.id)
        def roll(event):
            return rng.get(self.id, "agent/"+event, 10000, cfg.agent_draw)

        w, homes = self.worker, self.worker_home
        peer = self.peer
        pressure = np.minimum(world.memory.strained[self.home], 3)
        # One conversation can open a job lead, an extra shop search and a lesson.
        contact_bp = chance(cfg.contact_chance, 40*(self.team-50), 20*(self.initiative-50),
                            800*(self.goal == 3), -200*pressure)
        contact_roll = roll("contact")
        connected = (peer >= 0) & (contact_roll < contact_bp)
        self.scout = total_by(self.home, self.adult & connected, self.n) > 0
        lead = h.job[self.home[peer[w]]]
        referral = np.where(connected[w] & (lead != h.job[homes]), lead, -1)
        self.referral = self.homes(referral, -1)

        # Practice the weaker skill, with extra priority for the agent's goal.
        study_team = self.topic()
        skill = np.where(study_team, self.team, self.craft)
        mentor = connected & (np.where(study_team, self.team[peer], self.craft[peer]) > skill)
        access_bp = np.full_like(skill, cfg.practice_access*100)
        access_roll = roll("free time")
        available = (skill < 100) & (access_roll < access_bp)
        # Experienced residents often use their existing repertoire instead.
        explore_bp = (np.clip(8500 - 25*(self.craft+self.team) -
                              self.habit*cfg.habit_strength//2, 500, 9500)
                      if cfg.training_years else np.full_like(skill, 10000))
        explore_roll = roll("try a new technique")
        practice = available & (explore_roll < explore_bp)
        learning_bp = chance(cfg.learning_chance, 45*(self.aptitude-50), 25*(50-skill),
                             600*(self.goal == 0), 1000*mentor, -300*pressure)
        learning_roll = roll("practice")
        learned = practice & (learning_roll < learning_bp)
        step = np.where(skill < 60, 2, 1) if cfg.training_years else 3
        gain = np.minimum(step, 100-skill) * learned

        self.premium = self.homes(self.level[w] * RAISE_BP)
        self.ranking = self.homes((self.craft[w]-50)*15 + (self.team[w]-50)*5 +
                                  np.minimum(self.experience[w], 36)*8)
        self.loyalty = self.homes(90*(self.goal[w] == 2) - self.initiative[w]//2)
        self.log = dict(person=self.id, home=self.home+1, month=np.full_like(skill, rng.month),
            craft=self.craft, team=self.team, experience=self.experience, level=self.level,
            streak=self.streak, pressure=pressure, has_peer=peer >= 0, contact_bp=contact_bp,
            contact_roll=contact_roll, connected=connected, mentor=mentor, study_team=study_team,
            access_bp=access_bp, access_roll=access_roll, available=available, explore_bp=explore_bp,
            explore_roll=explore_roll, practice=practice, gain=gain, learning_bp=learning_bp,
            learning_roll=learning_roll, learned=learned)

    def perform(self, world, cfg, rng, work):
        """Resolve the actual assignment after hiring, before company accounts."""
        w, homes, f = self.worker, self.worker_home, world.f
        job = work["job"][homes]
        active = work["hours"][homes] > 0
        pressure = self.log["pressure"][w]
        # An ambitious worker takes the harder assignment more readily.
        stretch = active & (self.initiative[w] + 25*(self.goal[w] == 1) -
                            20*(self.goal[w] == 2) - 8*pressure >= 65)
        support = active & (f.feedback[job] > 0)
        task_bp = chance(cfg.task_chance, 60*(self.craft[w]-50), 20*(self.team[w]-50),
                         20*np.minimum(self.experience[w], 36), 500*support,
                         -300*pressure, -1000*stretch)
        task_roll = rng.get(self.id[w], "agent/task", 10000, cfg.agent_draw)
        completed = active & (task_roll < task_bp)
        output = np.where(completed, np.where(stretch, 800, 400), np.where(stretch, -400, -100))
        work["task_output_bp"] = self.homes(np.where(active, output, 0))
        work["career_premium"] = work["wage"] - work["offer_rate"]
        self.work = dict(job=job, active=active, stretch=stretch, support=support,
                         task_bp=task_bp, task_roll=task_roll, completed=completed,
                         referral=self.referral[homes], referral_used=work["referral_used"][homes],
                         premium=work["career_premium"][homes], wage=work["wage"][homes],
                         output_bp=work["task_output_bp"][homes])

    def finish(self, world, cfg, rng, work, firms):
        """A review cannot use skills learned this month or a future employer."""
        f = world.f
        w, homes = self.worker, self.worker_home
        info = self.work
        job, done = info["job"], info["completed"]
        tenured = ~work["moved"][homes] & (world.memory.tenure[homes] >= 2)
        # Only surviving firms review. A check can pass and still lose the slot.
        firm_roll = rng.get(f.id, "agent/review window", 10000, cfg.agent_draw)
        opening = (~f.closed) & (firm_roll < cfg.review_access*100)
        slots = np.where(opening, np.maximum(1, firms["filled"]//10), 0)
        eligible = done & tenured & (self.level[w] < MAX_LEVEL) & ~f.closed[job]
        review = eligible & opening[job]
        promo_bp = promotion_probability(cfg.promotion_chance, self.craft[w], self.team[w],
                                         self.experience[w], self.streak[w], self.level[w], info["stretch"])
        promo_roll = rng.get(self.id[w], "agent/promotion", 10000, cfg.agent_draw)
        passed = review & (promo_roll < promo_bp)
        tie = rng.get(self.id[w], "agent/promotion seat", 2**32, cfg.agent_draw)
        promoted, rank = allocate_reviews(job, passed, slots, tie, self.id[w])
        candidates = total_by(job, passed, len(f.id))
        successful = total_by(job, promoted, len(f.id))
        if np.any(successful > slots) or np.any(promoted & ~passed):
            raise ArithmeticError("Invalid promotion allocation")
        firms.update(review_slots=slots, candidates=candidates, promotions=successful)
        info.update(tenured=tenured, surviving=(job >= 0) & ~f.closed[job],
                    eligible=eligible, review_roll=np.where(job >= 0,firm_roll[job],0), review=review,
                    promotion_bp=promo_bp, promotion_roll=promo_roll, passed=passed, promoted=promoted,
                    seat_rank=rank, slots=np.where(job >= 0,slots[job],0),
                    contenders=np.where(job >= 0,candidates[job],0))
        work["promoted"] = self.homes(promoted)
        work["career_level"] = self.homes(self.level[w])

        # Effects go into next month's opening state. Keep levels on a job switch.
        e = self.log
        self.craft = self.craft + e["gain"] * ~e["study_team"]
        self.team = self.team + e["gain"] * e["study_team"]
        self.experience = self.experience.copy()
        self.experience[w] += info["active"]
        self.streak = self.streak.copy()
        self.streak[w] = np.where(done, self.streak[w]+1, 0)
        self.level = self.level.copy()
        self.level[w] += promoted
        if rng.year == 2026:
            for name, values in info.items():
                copy = np.full(len(self.id), -1 if name in ("job","referral") else 0, dtype=values.dtype)
                copy[w] = values
                e[name] = copy
            # IDs need 32 bits. Scores, month counters and draws fit into 16.
            self.records = pd.DataFrame({
                key: value if value.dtype == bool else value.astype(
                    np.int32 if key in ("person","home","job","referral","wage","premium","contenders") else np.int16)
                for key, value in e.items()
            })
        self.work = self.log = None
        return dict(lessons=int(e["learned"].sum()), contacts=int(e["connected"].sum()),
                    tasks=int(done.sum()), reviews=int(review.sum()), promotions=int(promoted.sum()))
