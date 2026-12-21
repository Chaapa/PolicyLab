"""One annual payment per renting household, assessed before title transfers."""
from dataclasses import dataclass

import numpy as np

from .law import DEFAULT_BURDEN, awards
from .applications import Decisions
from .property import FREE, SELF

TOTALS = ("rentEligible","rentFunded","rentClaim","rentAid","rentDenied","rentCovered")


@dataclass(frozen=True)
class Assessment:
    share: int
    maximum: int
    tenant: np.ndarray
    annual: np.ndarray
    gross: np.ndarray
    gap: np.ndarray
    ceiling: np.ndarray
    claim: np.ndarray
    decisions: Decisions | None = None

    def record(self,index,paid):
        return dict(home=int(index+1),tenant=bool(self.tenant[index]),share=self.share,
                    annual=int(self.annual[index]),gross=int(self.gross[index]),gap=int(self.gap[index]),
                    ceiling=int(self.ceiling[index]),claim=int(self.claim[index]),paid=int(paid[index]),
                    **({"application":self.decisions.record(index)} if self.decisions else {}))

    def settle(self,paid):
        if np.any((paid<0)|(paid>self.claim)):
            raise ArithmeticError("Payment outside rent entitlement")
        claimed,spent = int(self.claim.sum()),int(paid.sum())
        example = int(np.argmax(self.claim)) if claimed else None
        return dict(rentClaim=claimed,rentAid=spent,rentDenied=claimed-spent,
                    rentEligible=int((self.claim>0).sum()),rentFunded=int((paid>0).sum()),
                    rentCovered=int(((paid>0)&(paid==self.gap)).sum()),
                    rentAssessment=dict(share=self.share,maximum=self.maximum,
                        tenants=int(self.tenant.sum()),burdened=int((self.gap>0).sum()),
                        gap=int(self.gap.sum()),example=self.record(example,paid) if claimed else None))


def assess(family,rules):
    h,b = family.h,family.units
    # Inherited or reunited titles can still be marked as rented until the sale phase.
    tenant = (h.live & (b.title(h)!=SELF) & (b.title(h)!=FREE)
              & (b.investor[h.unit]!=np.arange(len(h.live))))
    annual = np.where(tenant,12*b.rent[h.unit],0)
    share = rules.get("rent_aid_target",{}).get("burden",DEFAULT_BURDEN)
    gross = np.maximum(0,h.gross)
    # Round the positive annual excess down once, including at a fractional boundary.
    gap = np.maximum(0,100*annual-share*gross)//100
    ceiling = awards(family,rules,"rent_aid")
    return Assessment(share,12*rules["rent_aid"],tenant,annual,gross,gap,ceiling,np.minimum(ceiling,gap))
