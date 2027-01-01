"""Add independent implementations without changing the locked evaluator."""
import benchmark as b
import pydegensac, poselib
old=b.baseline
b.MODES.update({"DEGENSAC":-101,"PoseLib":-102,"PoseLib-PROSAC":-103})
def baseline(a,c,q,seed,mode,t,budget=b.BUDGET):
    if mode=="DEGENSAC":
        h,_=pydegensac.findHomography(a,c,px_th=t,conf=.999,max_iters=budget,seed=seed)
        return h
    if mode.startswith("PoseLib"):
        h,_=poselib.estimate_homography(a,c,{"max_iterations":budget,"min_iterations":50,"success_prob":.999,
            "max_reproj_error":t,"seed":seed,"progressive_sampling":mode.endswith("PROSAC"),"max_prosac_iterations":budget})
        return h
    return old(a,c,q,seed,mode,t,budget)
b.baseline=baseline
if __name__=="__main__":b.main()
