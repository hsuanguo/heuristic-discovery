"""Build a union of four full orbits. Only the first contains the sampled latent state."""
from pathlib import Path
import subprocess
src=Path('limits.cpp').read_text()
def sub(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
sub('    bool make(const Z*y, const double*z, int M, const Truth&T){','    double startC=0.,startU=0.;\n    bool make(const Z*y, const double*z, int M, const Truth&T,int side=0){')
sub('int ic=-1;double fc=0;','int ic=-1;double fc=frac(startC+side*.25);\n        if(side==0)')
sub('if(ic<0||!(fc>=0&&fc<1))return false;', 'if(!side){if(ic<0||!(fc>=0&&fc<1))return false;startC=fc;}')
sub('tu=4*sq(sin(T.h/9)),fu=0;','tu=4*sq(sin(T.h/9)),fu=frac(startU+side*.75);')
sub('for(int j=-1;j<int(rows.size());j++)','for(int j=side?0:-1;j<int(rows.size());j++)')
sub('return ti>=0&&total>0;', 'if(!side)startU=fu;return (side||ti>=0)&&isfinite(total)&&total>0;')
sub('{1.,0.,1.,0.,-.24,1.,0.,1.}', '{0.,0.,0.,0.,0.,1.,0.,0.}')
sub('double weighted=0;','''vector<Pair> all;
        double mass=0,opt=0,nom=0,mxfrac=0,lowcv=0;
        for(int side=0;side<4;side++){
        if(side&&!make(y,z,M,T,side))return failure;
        double weighted=0;''')
sub('if(r==0){','if(r==0&&side==0){')
sub('double R=frac(rad+shift(i1)*invK),P=frac(p+shift(i2)*invK);','double R=frac(rad+shift(i1)*invK+.25*side),P=frac(p+shift(i2)*invK+.5*side);')
sub('u0*roots[shift(i3)]','u0*roots[(shift(i3)+3*side*(K/4))&(K-1)]')
sub('b0*roots[shift(i4)]','b0*roots[(shift(i4)+side*(K/4))&(K-1)]')
i=src.index('        if(k!=K||!truth')
j=src.index('\n    }\n};',i)
src=src[:i]+'''        if(k!=K||(!side&&!truth)||!isfinite(den)||(!side&&den<=0))return failure;
        if(den<=0)continue;
        double local=cover::solve(pairs).score;
        if(side==0){nom=min(1.,local/den+1e-10);lowcv=weighted/den;}
        for(auto p:pairs)all.push_back({p.lo,p.hi,p.w*total});
        opt+=local*total;
        mass+=den*total;
        mxfrac=max(mxfrac,den*total);
        }
        if(!(mass>0&&isfinite(mass)))return failure;
        double merged=cover::solve(all).score;
        // A numerical safety margin in the gain, not an interval arithmetic proof.
        double gain=clamp((opt-merged)/mass-1e-9,0.,1.);
        return {gain,opt/mass,merged/mass,nom,lowcv,0.,mxfrac/mass,double(all.size())};
''' +src[j:]
Path('fine/nested.cpp').write_text(src)
subprocess.run('g++ -std=c++17 -O3 -march=native -fno-fast-math -shared -fPIC -I. fine/nested.cpp -o fine/nested.so'.split(),check=True)
