"""Only these frozen alternatives enter the one-shot check."""
from common import validate, finish

SHORTLIST = ['radial','tiny','lag','balanced','sine','sinc','rmsfix','rmsn','avgn']


def decide(scores):
    top = max(scores[k]['all']['hits'] for k in SHORTLIST)
    ties = [k for k in SHORTLIST if (top-scores[k]['all']['hits'])*1000 <= scores[k]['all']['n']]
    return min(ties,key=lambda k:(scores[k]['size'],-scores[k]['all']['hits'],k))


if __name__=='__main__':
    scores = validate('check',SHORTLIST,'radial','check')
    name = decide(scores)
    print('winner',name)
    finish('decision.json',dict(primary=name,baseline='radial',shortlist=SHORTLIST,
           identities={k:scores[k]['sha256'] for k in SHORTLIST}))
