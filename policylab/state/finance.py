"""Three competing loan books. Money in cents and annual rates in basis points.

A loan creates a transferable bank liability. Principal payments extinguish
that liability. Write-offs remove the loan asset and leave the money in use.
Interest is paid into bank reserves. Outside clearing is consolidated.
"""
from collections import deque
import numpy as np

LENDERS = ("Valley Mutual", "Summit Commercial", "Frontier Credit")
POLICY = dict(money_issue=0, startup_drive=100, rate_response=100)
LIMITS = dict(money_issue=(0,500), startup_drive=(0,300), rate_response=(0,200))


def change_bp(now, before):
    return int(round(10000*(now-before)/before)) if before else 0


def by_bank(lender, amounts):
    out = np.zeros(3,dtype=np.int64)
    keep = lender>=0
    np.add.at(out,lender[keep],amounts[keep])
    if amounts[~keep].any():
        raise ArithmeticError("A loan has no lender")
    return out


class Finance:
    def __init__(self,h,f):
        self.workers = int(h.worker.sum())
        self.jobs = self.workers
        self.reserves = int(f.staff.sum())*np.array([7000,6000,5000],dtype=np.int64)
        self.deposits = np.zeros(3,dtype=np.int64)
        self.credit = self.deposits.copy()
        self.capital = self.reserves.copy()
        self.initial_equity = self.capital.copy()
        self.new_equity = 0
        self.issued = self.correction = self.momentum = 0
        self.quotes = deque(maxlen=13)
        self.output = deque(maxlen=6)
        self.demand = np.zeros(3,dtype=np.int64)
        self.limits = np.array([14,12,16])
        self.liquidity = np.array([14,16,12])
        self.start_staff = np.bincount(f.market,weights=f.staff,minlength=12).astype(np.int64)
        for k in ("founder","equity_in","odds","roll","lender"):
            setattr(f,k,np.zeros_like(f.id))
        f.lender.fill(-1)

    def annual_review(self,enabled):
        """Optional recapitalization at the start of January, out of external savings."""
        funds = np.where((self.capital<=0) & enabled,self.initial_equity-self.capital,0)
        self.reserves += funds
        self.capital += funds
        self.new_equity = int(funds.sum())

    def prepare(self,h,f,controls,quote):
        """Respond to the last observed prices and jobs before placing new orders."""
        observed = list(self.quotes)
        price_pressure = change_bp(observed[-1],observed[-4])-50 if len(observed)>=4 else 0
        slack = max(0,10000*(self.workers-self.jobs)//max(1,self.workers)-350)
        desired = int(np.clip((price_pressure*2-slack//2)*controls["rate_response"]//100,-500,800))
        self.correction = (self.correction+int(np.clip(desired-self.correction,-125,125))
                           if controls["rate_response"] else 0)
        self.policy = int(np.clip(controls["loan_rate"]*100+self.correction,0,4000))
        self.grant = h.size*controls["money_issue"]*100
        self.issued += int(self.grant.sum())
        self.quotes.append(quote)
        self.prior_money = self.deposits.copy()
        self.prior_equity = self.capital.copy()
        # Price offers depend only on lagged risk, sector fit, liquidity and leverage.
        load = self.credit*100//np.maximum(1,self.capital)
        risk = np.clip(-f.feedback//350,0,420)+f.loan*180//(f.staff*230000)
        offsets = np.array([190,230,260]) + np.maximum(0,load-200)//2
        sector = (np.arange(3)[:,None]!=f.sector)*145
        fit = np.stack((np.where(f.staff<10,-60,40),np.where(f.staff>=10,-80,50),
                        np.where(f.entrant,-145,0)))
        self.rates = np.clip(self.policy+offsets[:,None]+risk+sector+fit,0,6000)
        self.holders = f.lender.copy()
        self.old_rate = self.rates[np.maximum(0,f.lender),f.id]
        self.old_rate[f.loan==0] = 0

    def interest(self,f):
        return (f.loan*self.old_rate+60000)//120000

    def lend(self,f,industrial,repaid,request,rng,allocate):
        """A borrower takes the least expensive funded offer. Existing lines stay put."""
        self.repayments = by_bank(self.holders,repaid)
        self.receipts = by_bank(self.holders,industrial["interest"])
        self.reserves += self.receipts
        self.deposits -= self.repayments
        self.credit -= self.repayments
        self.capital += self.receipts
        room = np.maximum(0,np.minimum(
            self.capital*100//self.limits-self.credit,
            self.reserves*100//self.liquidity-self.deposits))
        f.lender[f.loan==0] = -1
        eligible = ((f.lender<0)|(f.lender==np.arange(3)[:,None])) & (room[:,None]>0)
        quotes = np.where(eligible,self.rates,100000)
        order = np.argsort(quotes,axis=0,kind="stable")
        borrowed = np.zeros_like(f.loan)
        tie = rng.get(f.id,"lending queue",2**32)
        for rank in order:
            for j in range(3):
                selected = (rank==j)&eligible[j]&(borrowed==0)&(request>0)
                if room[j]<=0 or not selected.any():
                    continue
                need = request[selected]
                awarded = allocate(min(int(room[j]),int(need.sum())),need,tie[selected])
                borrowed[selected] = awarded
                f.lender[np.flatnonzero(selected)[awarded>0]] = j
                room[j] -= awarded.sum()
        self.advances = by_bank(f.lender,borrowed)
        self.deposits += self.advances
        self.credit += self.advances
        self.room = room
        self.short = int((request-borrowed).sum())
        rates = np.where(f.lender>=0,self.rates[np.maximum(0,f.lender),f.id],0)
        industrial.update(lender=f.lender+1,charge_bp=self.old_rate,loan_bp=rates,
                          requested=request,offers=eligible.sum(axis=0)*(request>0),
                          **{f"offer_{j}":np.where(eligible[j],self.rates[j],-1) for j in range(3)})
        return borrowed

    def close(self,f,bad):
        self.losses = by_bank(f.lender,bad)
        self.credit -= self.losses
        self.capital -= self.losses
        f.lender[f.loan==0] = -1
        if (np.any(self.credit!=by_bank(f.lender,f.loan)) or np.any(self.deposits<0)
                or np.any(self.capital!=self.reserves+self.credit-self.deposits)
                or np.any(self.capital-self.prior_equity!=self.receipts-self.losses)
                or np.any(self.deposits-self.prior_money!=self.advances-self.repayments)):
            raise ArithmeticError("Bank assets, issued deposits or equity failed to reconcile")

    def snapshot(self,f,production):
        self.jobs = int(f["filled"].sum())
        self.output.append(production)
        out = list(self.output)
        ready = len(out)==6 and sum(out[:3])>0
        self.momentum = change_bp(sum(out[3:]),sum(out[:3])) if ready else 0
        money = int(self.deposits.sum())
        prices = self.quotes
        keys = dict(bank_cash=self.reserves,bank_equity=self.capital,bank_money=self.deposits,
                    loans=self.credit,interest=self.receipts,borrowed=self.advances,repaid=self.repayments,
                    defaulted=self.losses)
        result = {k:int(v.sum()) for k,v in keys.items()}
        for k,v in keys.items():
            for j,value in enumerate(v):
                result[f"b{j}_{k}"] = int(value)
        for j in range(3):
            mask = (f["lender"]==j+1)&(f["loans"]>0)
            principal = int(self.credit[j])
            result[f"b{j}_clients"] = int(mask.sum())
            result[f"b{j}_rate"] = int((f["loan_bp"][mask]*f["loans"][mask]).sum()//max(1,principal))
        result.update(
            policy_bp=self.policy,issuance=int(self.grant.sum()),issuer=-int(self.grant.sum()),
            base_issued=self.issued,money_created=self.issued+money,credit_gap=self.short,
            bank=int(self.receipts.sum()-(self.deposits-self.prior_money).sum()),
            inflation_bp=change_bp(prices[-1],prices[-2]) if len(prices)>1 else 0,
            price_index=round(prices[-1]/3),cycle_bp=self.momentum,cycle_ready=int(ready),
            startups=int((f["equity_in"]>0).sum()),founder_cash=int(f["equity_in"].sum()),
            founder_pay=int(f["distribution"][f["founder"]>0].sum()),
            surviving_startups=int(((f["founder"]>0)&~f["closed"]).sum()),
            closures=int(f["closed_now"].sum()))
        return result
