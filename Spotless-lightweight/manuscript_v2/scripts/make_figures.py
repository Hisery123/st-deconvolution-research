"""All manuscript figures.  Values are read from data/*.tsv (written by analyze.py,
liver_audit.py and convergence.py); only Fig. 1 is a schematic."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap
R=Path(__file__).resolve().parents[1]; D=R/"data"; F=R/"figures"; F.mkdir(exist_ok=True)
INK="#191919"; SEC="#5c5c5c"; GRID="#e4e4e4"
plt.rcParams.update({"font.family":"Arial","font.size":7.5,"axes.labelsize":7.5,"axes.titlesize":8,"xtick.labelsize":7,"ytick.labelsize":7,"legend.fontsize":7,
 "axes.linewidth":.6,"axes.edgecolor":SEC,"axes.labelcolor":INK,"xtick.color":SEC,"ytick.color":SEC,"text.color":INK,"xtick.major.width":.5,"ytick.major.width":.5,"xtick.major.size":2.5,"ytick.major.size":2.5,
 "axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"svg.fonttype":"none","legend.frameon":False,"mathtext.fontset":"dejavusans"})
C={"PR-NNLS":"#257de0","NNLS":"#8a8a8a","RCTD":"#f47230","SpatialDWLS":"#00a383","MuSiC":"#d99500","NLSDeconv":"#d9608f"}
MK={"PR-NNLS":"o","NNLS":"s","RCTD":"^","SpatialDWLS":"D","MuSiC":"v","NLSDeconv":"h"}
OR=["PR-NNLS","NNLS","RCTD","SpatialDWLS","MuSiC","NLSDeconv"]
SC=["s1_2_rep2","s2_4_rep2","s3_7_rep2","s4_1_rep2","s5_4_rep2","s6_8_rep2","s7_9_rep2"]
SL=["Cortex","Cereb.\n(cell)","Cereb.\n(nuc.)","Hippo-\ncampus","Kidney","SCC","Mela-\nnoma"]
BLUE=LinearSegmentedColormap.from_list("b",["#f4f9ff","#cce3fd","#84b9f3","#338ced","#1b64be","#0e3d7e"])
rd=lambda n:pd.read_csv(D/n,sep="\t")
def save(f,n):
    f.savefig(F/f"{n}.pdf",bbox_inches="tight",pad_inches=.03); f.savefig(F/f"{n}.svg",bbox_inches="tight",pad_inches=.03); f.savefig(F/f"{n}.png",dpi=220,bbox_inches="tight",pad_inches=.03); plt.close(f)
def let(ax,l,x=-.14,y=1.06): ax.text(x,y,l,transform=ax.transAxes,fontsize=10,fontweight="bold",va="bottom")
def grid(ax,a="y"): ax.grid(axis=a,color=GRID,lw=.6); ax.set_axisbelow(True)

def fig1():
    f=plt.figure(figsize=(7.2,5.0)); ax=f.add_axes([0,.34,1,.66]); ax.set_xlim(0,100); ax.set_ylim(0,46); ax.axis("off")
    ax.text(.3,44.6,"a",fontsize=10,fontweight="bold",va="center")
    def box(x,y,w,h,fc="#f6f8fa",ec="#b8c0c8",lw=.8): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=1.1",fc=fc,ec=ec,lw=lw))
    def ar(a,b,c=SEC,cs="arc3",lw=1.1): ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=8,lw=lw,color=c,connectionstyle=cs,shrinkA=0,shrinkB=0))
    def t(x,y,s,fs=7,b=False,c=INK,ha="center",va="center"): ax.text(x,y,s,fontsize=fs,fontweight="bold" if b else "normal",color=c,ha=ha,va=va,linespacing=1.3)
    rng=np.random.default_rng(3)
    def mat(x,y,w,h,nr,nc,M): 
        for i in range(nr):
            for j in range(nc): ax.add_patch(Rectangle((x+j*w/nc,y+h-(i+1)*h/nr),w/nc*.93,h/nr*.93,fc=BLUE(M[i,j]),ec="none"))
    # inputs
    t(9,44,"Inputs",8,True); box(1,24.5,16.5,17.5); t(9.2,40,"Single-cell reference",7,True)
    lab=np.repeat([0,1,2],[4,3,3]); base=rng.random((6,3))**1.6; M=np.clip(base[:,lab]*(.75+.5*rng.random((6,10))),0,1); mat(3.6,28.8,11.5,8.2,6,10,M)
    cc=["#f47230","#00a383","#6a4ce2"]
    for j,l in enumerate(lab): ax.add_patch(Rectangle((3.6+j*1.15,37.4),1.07,.9,fc=cc[l],ec="none"))
    t(9.3,26.6,"counts, genes × cells\nwith cell-type labels",6.3,c=SEC)
    box(1,3.5,16.5,18.5); t(9.2,20,"Spatial counts",7,True); Y=rng.random((6,8))**1.4; mat(3.6,8.3,11.5,9.4,6,8,Y); t(9.3,5.9,r"$\mathbf{Y}$: genes × spots",6.3,c=SEC)
    # step 1
    t(29.5,44,"1  Reference profile",8,True); box(22,14,15.5,28); mat(25,24.5,9.5,13.5,6,3,base)
    for j in range(3): ax.add_patch(Rectangle((25+j*9.5/3,38.4),9.5/3*.93,.9,fc=cc[j],ec="none"))
    t(29.7,21.7,r"$\mathbf{B}$: $G\times K$",7); t(29.7,17.4,"mean count per type,\nshared genes only",6.3,c=SEC)
    ar((17.8,33),(21.7,33)); ar((17.8,9),(41.7,9)); t(29.7,10.8,"raw counts, shared genes",6.3,c=SEC)
    # core
    t(58,44,"2  Poisson-type reweighted NNLS, spot by spot",8,True); box(42,3.5,32.5,38.5,fc="#eef5fe",ec="#257de0",lw=1.1)
    box(44.5,32.5,27.5,7.6,fc="white"); t(58.2,38.2,"Initialisation (ordinary NNLS)",6.8,True); t(58.2,34.8,r"$\mathbf{x}^{(0)}=\mathrm{arg\,min}_{\mathbf{x}\geq 0}\,\Vert\mathbf{y}-\mathbf{B}\mathbf{x}\Vert^2$",7)
    box(44.5,19,21.5,9.6,fc="white"); t(55.2,26.7,"Fitted means and weights",6.8,True); t(55.2,22.3,r"$\mu=\mathbf{B}\mathbf{x}^{(t-1)}$"+"\n"+r"$w_g^2=1/\max(\mu_g,1)$",7)
    box(44.5,6,21.5,9.6,fc="white"); t(55.2,13.7,"Weighted NNLS",6.8,True); t(55.2,9.5,r"$\mathbf{x}^{(t)}=\mathrm{arg\,min}_{\mathbf{x}\geq 0}$"+"\n"+r"$\Vert\mathrm{diag}(\mathbf{w})(\mathbf{y}-\mathbf{B}\mathbf{x})\Vert^2$",7)
    ar((55.2,32.2),(55.2,28.9)); ar((55.2,18.7),(55.2,15.9))
    ax.plot([66.3,70,70],[10.8,10.8,23.8],color="#257de0",lw=1.3,solid_capstyle="round"); ar((70,23.8),(66.4,23.8),c="#257de0",lw=1.3)
    t(72.3,17.3,r"$t=1,\ldots,5$",7,True,c="#1b64be"); ax.texts[-1].set_rotation(90)
    ar((37.8,26),(41.7,26))
    # output
    t(88.5,44,"3  Composition",8,True); box(79,3.5,20,38.5); ar((74.8,23),(78.7,23))
    t(89,39.8,"Close, threshold, close",6.8,True); t(89,36.3,r"$p_k=x_k/\Sigma_j x_j$",7); t(89,33.2,r"$p_k<0.02\;\rightarrow\;0$, rescale",7)
    p=np.array([.55,.30,.135,.015]); q=np.where(p<.02,0,p); q/=q.sum(); cq=cc+["#8a8a8a"]
    for y0,v,l in((26,p,"before"),(20,q,"after")):
        x=81.5
        for a,k in zip(v,cq): ax.add_patch(Rectangle((x,y0),15*a*.985,3,fc=k,ec="none")); x+=15*a
        t(81.5,y0+4,l,6.2,c=SEC,ha="left")
    t(89,16.8,"Output",6.8,True); mat(82.5,8.6,13,5.8,3,8,np.clip(rng.dirichlet([.5]*3,8).T,0,1)); t(89,6,r"$\hat{\mathbf{P}}$: types × spots",6.3,c=SEC)
    # b, c
    mu=np.logspace(-2,3,400); L=[("NNLS: constant",np.ones_like(mu),"#8a8a8a","--"),("PR-NNLS: "+r"$\max(\mu,1)$",np.maximum(mu,1),C["PR-NNLS"],"-"),("Inverse-square: "+r"$\max(\mu,1)^2$",np.maximum(mu,1)**2,C["SpatialDWLS"],"-.")]
    a=f.add_axes([.085,.075,.36,.215]); b=f.add_axes([.60,.075,.36,.215])
    for n,v,c,s in L: a.loglog(mu,v,color=c,ls=s,lw=1.6,label=n); b.loglog(mu,mu/v,color=c,ls=s,lw=1.6)
    a.set_xlabel(r"Fitted mean count $\mu$"); a.set_ylabel("Assumed variance"); a.set_ylim(.3,2e6); a.legend(loc="upper left",handlelength=2.4,borderaxespad=0); grid(a)
    b.set_xlabel(r"Fitted mean count $\mu$"); b.set_ylabel("Expected loss per gene"); grid(b); b.set_ylim(5e-4,3e3)
    a.text(-.2,1.04,"b",transform=a.transAxes,fontsize=10,fontweight="bold"); b.text(-.2,1.04,"c",transform=b.transAxes,fontsize=10,fontweight="bold")
    save(f,"fig1_framework")

def heat(ax,h,k,low=True,title="",fmt="{:.3f}",cb=None):
    P=h.pivot(index="method",columns="scenario",values=k).loc[OR,SC]; P["med"]=P.median(axis=1); V=P.to_numpy(); W=V if low else 1-V
    lo,hi=np.nanmin(W),np.nanmax(W); X=(W-lo)/(hi-lo)
    for i in range(6):
        for j in range(8):
            x=j+(.18 if j==7 else 0); bad=not np.isfinite(V[i,j]); ax.add_patch(Rectangle((x,5-i),.96,.94,fc="#eeeeee" if bad else BLUE(.05+.85*X[i,j]),ec="none"))
            col=V[:,j]; best=(np.nanmin(col) if low else np.nanmax(col))==V[i,j]
            ax.text(x+.48,5-i+.47,"NA" if bad else fmt.format(V[i,j]),ha="center",va="center",fontsize=6.5,color="white" if (not bad and X[i,j]>.5) else INK,fontweight="bold" if best else "normal")
    ax.set_xlim(0,8.2); ax.set_ylim(0,6); ax.set_xticks([.48+j+(.18 if j==7 else 0) for j in range(8)],SL+["Median"],fontsize=6.3); ax.set_yticks([5.47-i for i in range(6)],OR); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    for l in ax.get_xticklabels()+ax.get_yticklabels(): l.set_color(INK)
    ax.set_title(title,loc="left",pad=5)

def fig2():
    h=rd("heldout_metrics.tsv"); f=plt.figure(figsize=(7.2,5.3)); g=f.add_gridspec(2,1,height_ratios=[1.05,1],hspace=.42); u=g[0].subgridspec(1,2,wspace=.33); l=g[1].subgridspec(1,3,wspace=.42)
    a=f.add_subplot(u[0]); heat(a,h,"jsd",title="Jensen–Shannon divergence (lower is better)"); let(a,"a",-.2,1.03); b=f.add_subplot(u[1]); heat(b,h,"RMSE",title="RMSE (lower is better)"); let(b,"b",-.2,1.03)
    for x,(k,n) in enumerate([("jsd","JSD: baseline − PR-NNLS"),("RMSE","RMSE: baseline − PR-NNLS"),("F1","F1: PR-NNLS − baseline")]):
        ax=f.add_subplot(l[x]); P=h.pivot(index="scenario",columns="method",values=k)
        for i,m in enumerate(OR[1:]):
            d=(P[m]-P["PR-NNLS"]) if k!="F1" else (P["PR-NNLS"]-P[m]); y=4-i; ax.scatter(d,y+np.linspace(-.2,.2,7),s=17,marker=MK[m],color=C[m],ec="white",lw=.4,zorder=3); ax.plot([d.median()]*2,[y-.33,y+.33],color=INK,lw=1.6,zorder=4)
            ax.text(1.02,y,f"{int((d>0).sum())}/7",transform=ax.get_yaxis_transform(),ha="left",va="center",fontsize=6.5,color=SEC)
        ax.axvline(0,color=SEC,lw=.8); ax.set_yticks(range(5),OR[1:][::-1] if x==0 else [""]*5); ax.set_ylim(-.6,4.65); ax.set_xlabel(n+"\n(positive favours PR-NNLS)"); grid(ax,"x"); let(ax,"cde"[x],-.42 if x==0 else -.1,1.0)
        for q in ax.get_yticklabels(): q.set_color(INK)
    save(f,"fig2_simulation")

def fig3():
    a=rd("ablation_metrics.tsv"); arms=["NNLS","Threshold only","Reweighting only","PR-NNLS","Inverse-square weights"]; cl=["#8a8a8a","#b9b9b9","#84b9f3","#257de0","#00a383"]; tl=["NNLS","+ threshold","+ reweighting","PR-NNLS (both)","inverse-square"]
    f,ax=plt.subplots(2,3,figsize=(7.2,4.7)); 
    for i,(k,n) in enumerate([("jsd","JSD ↓"),("RMSE","RMSE ↓"),("F1","F1 ↑"),("precision","Precision ↑"),("sensitivity","Recall ↑"),("prc","AUPRC ↑")]):
        x=ax.flat[i]; P=a.pivot(index="scenario",columns="arm",values=k).loc[SC,arms]
        for _,r in P.iterrows(): x.plot(range(4),r.iloc[:4],color="#c9c9c9",lw=.8,zorder=1); x.plot([2,4],r.iloc[[2,4]],color="#c9c9c9",lw=.6,ls=":",zorder=1)
        for j in range(5): x.scatter([j]*7,P.iloc[:,j],s=15,color=cl[j],ec="white",lw=.4,zorder=3); x.plot([j-.3,j+.3],[P.iloc[:,j].median()]*2,color=INK,lw=1.7,zorder=4)
        x.set_xticks(range(5),tl if i>2 else [""]*5,rotation=40,ha="right",rotation_mode="anchor",fontsize=6.6); x.set_title(n,loc="left"); grid(x); let(x,"abcdef"[i],-.2,1.03); x.axvline(3.5,color=GRID,lw=1)
    f.subplots_adjust(hspace=.24,wspace=.32); save(f,"fig3_ablation")

def fig4():
    s=rd("sensitivity_metrics.tsv"); c=rd("convergence_tv.tsv"); f,ax=plt.subplots(2,3,figsize=(7.2,4.2)); S=[("s1_1_rep1","Cortex","#257de0","o"),("s5_1_rep1","Kidney","#f47230","^")]
    I=s[s.tau==.02]; T=s[s["T"]==5].sort_values("tau")
    for z,n,co,m in S:
        d=I[I.scenario==z]; kw=dict(color=co,marker=m,ms=4.5,lw=1.5,mec="white",mew=.4,label=n)
        ax[0,0].plot(d["T"],d.jsd,**kw); ax[0,1].plot(d["T"],d.F1,**kw); e=c[c.scenario==z]; ax[0,2].semilogy(e["T"],e.mean_tv_to_T10,**kw)
        d=T[T.scenario==z]; ax[1,0].plot(d.tau*100,d.jsd,**kw); ax[1,1].plot(d.tau*100,d.F1,**kw); ax[1,2].plot(d.tau*100,d.sensitivity,**kw); ax[1,2].plot(d.tau*100,d.prc,**{**kw,"ls":":","mfc":"white","mec":co,"mew":1,"label":None})
    for i,(x,n) in enumerate(zip(ax.flat,["JSD","F1","Mean TV to T = 10","JSD","F1","Recall (—), AUPRC (···)"])):
        x.set_ylabel(n); grid(x); let(x,"abcdef"[i],-.24,1.0)
        if i<3: x.axvline(5,color=INK,lw=.7,ls=(0,(2,2))); x.set_xlabel("Reweighting iterations T"); x.set_xticks([0,1,2,3,5,7,10] if i<2 else [0,1,2,3,5,7])
        else: x.axvline(2,color=INK,lw=.7,ls=(0,(2,2))); x.set_xlabel("Threshold τ (%)"); x.set_xticks([0,1,2,3,5])
    for x in (ax[0,0],ax[1,0]): x.set_ylim(0,None)
    ax[0,0].legend(loc="upper right"); f.subplots_adjust(hspace=.42,wspace=.42); save(f,"fig4_sensitivity")

def fig5():
    g=rd("imaging_metrics.tsv"); M=OR[:4]; f,ax=plt.subplots(2,4,figsize=(7.2,3.9),sharey="col")
    for r,(d,n) in enumerate([("cortex_svz","Cortex–SVZ"),("olfactory_bulb","Olfactory bulb")]):
        for c,(k,t) in enumerate([("jsd","JSD ↓"),("RMSE","RMSE ↓"),("F1","F1 ↑"),("prc","AUPRC ↑")]):
            x=ax[r,c]; P=g[g.dataset==d].pivot(index="fov",columns="method",values=k)[M]
            for _,q in P.iterrows(): x.plot(range(4),q,color="#d3d3d3",lw=.7,zorder=1)
            for j,m in enumerate(M): x.scatter([j]*7,P[m],s=17,marker=MK[m],color=C[m],ec="white",lw=.4,zorder=3); x.plot([j-.3,j+.3],[P[m].median()]*2,color=INK,lw=1.7,zorder=4)
            x.set_xticks(range(4),M if r else [""]*4,rotation=40,ha="right",rotation_mode="anchor"); grid(x); x.set_xlim(-.5,3.5)
            if r==0: x.set_title(t,loc="left")
            if c==0: x.set_ylabel(n,fontweight="bold")
            let(x,"abcdefgh"[r*4+c],-.24,1.02)
    f.subplots_adjust(hspace=.2,wspace=.36); save(f,"fig5_imaging")

def fig6():
    d=rd("liver_spot_predictions.tsv.gz"); l=rd("liver_metrics.tsv"); mc=pd.read_csv(D/"liver_mean_composition_pct.tsv",sep="\t",index_col=0); s=d[d.slice=="JB01"]; M=["PR-NNLS","RCTD","SpatialDWLS"]
    f=plt.figure(figsize=(7.2,5.5)); g=f.add_gridspec(4,4,height_ratios=[1,1,1,1.75],hspace=.12,wspace=.12)
    def sp(ax,q,c,cm=None,vm=None): ax.set_aspect(np.sqrt(3)); h=ax.scatter(q.col,q.row,c=c,cmap=cm,vmin=0,vmax=vm,s=4.6,lw=0,rasterized=True); ax.set_ylim(q.row.max()+2,q.row.min()-2); ax.axis("off"); return h
    ax=f.add_subplot(g[0,0]); q=s[s.method=="NNLS"]; Z={"Central":"#6a4ce2","Mid":"#d6d6d6","Periportal":"#f7c9ae","Portal":"#d6450c"}; sp(ax,q,q.zone.map(Z).tolist()); ax.set_title("Zonation annotation",fontsize=7.5); let(ax,"a",-.05,1.0)
    k=f.add_subplot(g[1,0]); k.axis("off")
    for i,(z,c) in enumerate(Z.items()): k.scatter(.12,.93-.2*i,s=22,color=c,transform=k.transAxes); k.text(.2,.93-.2*i,f"{z} (n = {(q.zone==z).sum()})",transform=k.transAxes,va="center",fontsize=7)
    
    for r,(t,n) in enumerate([("Hepatocytes","Hepatocytes"),("CentralVeinEndothelialcells","Central vein ECs"),("PortalVeinEndothelialcells","Portal vein ECs")]):
        vm=1 if r==0 else .1
        for c,m in enumerate(M):
            ax=f.add_subplot(g[r,c+1]); h=sp(ax,s[s.method==m],s[s.method==m][t],BLUE,vm)
            if r==0: ax.set_title(m,fontsize=8,fontweight="bold")
            if c==0: ax.text(-.02,.5,n,transform=ax.transAxes,rotation=90,va="center",ha="right",fontsize=7.5); (let(ax,"b",-.17,1.0) if r==0 else None)
            if c==2:
                ca=ax.inset_axes([1.03,.12,.05,.76]); b=f.colorbar(h,cax=ca); b.outline.set_visible(False); b.ax.tick_params(length=0,labelsize=6.3); b.set_ticks([0,vm/2,vm]); b.set_ticklabels(["0",f"{vm/2:g}",("≥" if r else "")+f"{vm:g}"])
    w=g[3,:].subgridspec(1,2,width_ratios=[1.45,1],wspace=.85); ax=f.add_subplot(w[0]); K=[("Hepatocytes","Hepatocytes","#257de0"),("Kupffercells","Kupffer cells","#f47230"),("Tcells","T cells","#6a4ce2"),("LSECs","LSECs","#00b894"),("Cholangiocytes","Cholangiocytes","#f2a600")]
    B=["Reference","NNLS","PR-NNLS","RCTD","SpatialDWLS"]; o=mc.drop([a for a,_,_ in K]).sum()
    for i,m in enumerate(B):
        x=0
        for a,n,c in K+[("o","Other four types","#bdbdbd")]:
            v=o[m] if a=="o" else mc.loc[a,m]; ax.barh(4-i,max(v-.35,0),left=x,height=.62,color=c,label=n if i==0 else None); 
            if v>9: ax.text(x+v/2,4-i,f"{v:.0f}",ha="center",va="center",fontsize=6.6,color="white")
            x+=v
    ax.set_yticks(range(5),["snRNA-seq reference" if b=="Reference" else b for b in B[::-1]]); ax.set_xlim(0,100); ax.set_xlabel("Mean predicted composition, four slides (%)"); ax.legend(loc="center left",bbox_to_anchor=(1.0,.5),handlelength=.9,handleheight=.9); let(ax,"c",-.24,1.0)
    y=f.add_subplot(w[1]); M4=["NNLS","PR-NNLS","RCTD","SpatialDWLS"]
    for j,m in enumerate(M4): v=l[l.Method==m].AUPRC; y.scatter(j+np.linspace(-.18,.18,4),v,s=20,marker=MK[m],color=C[m],ec="white",lw=.4,zorder=3); y.plot([j-.32,j+.32],[v.mean()]*2,color=INK,lw=1.7,zorder=2)
    y.axhline(.5,color=SEC,lw=.8,ls=(0,(3,2))); 
    y.set_xticks(range(4),M4,rotation=40,ha="right",rotation_mode="anchor"); y.set_ylim(.4,1); y.set_ylabel("Vein-EC AUPRC"); grid(y); let(y,"d",-.3,1.0)
    save(f,"fig6_liver")

def fig7():
    h=rd("heldout_runtime.tsv"); m=rd("heldout_metrics.tsv"); t=rd("repeated_timing.tsv"); s=rd("scale.tsv"); f,ax=plt.subplots(2,2,figsize=(7.2,5.2)); M5=OR[:5]; M4=OR[:4]
    x=ax[0,0]
    off={"PR-NNLS":(6,-10,"left"),"NNLS":(0,8,"center"),"RCTD":(-6,-11,"center"),"SpatialDWLS":(5,6,"left"),"MuSiC":(-5,7,"right")}
    for k in M5:
        a=h[h.method==k]; b=m[m.method==k]; X,Y=a.sec.median(),b.jsd.median(); x.scatter(a.set_index("dataset").sec.loc[SC],b.set_index("scenario").jsd.loc[SC],s=11,marker=MK[k],color=C[k],alpha=.35,lw=0); x.scatter(X,Y,s=62,marker=MK[k],color=C[k],ec="white",lw=.8,zorder=4); dx,dy,ha=off[k]; x.annotate(k,(X,Y),(dx,dy),textcoords="offset points",ha=ha,fontsize=7,fontweight="bold",zorder=5)
    x.set_xscale("log"); x.set_xlabel("Task run time (s, log scale)"); x.set_ylabel("JSD"); x.set_xticks([5,10,30,100,300],["5","10","30","100","300"]); x.minorticks_off(); x.set_ylim(0,.45); grid(x,"both")
    x=ax[0,1]
    for j,k in enumerate(M5): v=h[h.method==k].rss; x.scatter(j+np.linspace(-.2,.2,7),v,s=17,marker=MK[k],color=C[k],ec="white",lw=.4,zorder=3); x.plot([j-.33,j+.33],[v.median()]*2,color=INK,lw=1.7,zorder=2)
    x.set_xticks(range(5),M5,rotation=25,ha="right",rotation_mode="anchor"); x.set_ylabel("Peak resident memory (GB)"); x.set_ylim(0,None); grid(x)
    x=ax[1,0]
    for gi,(z,n) in enumerate([("s1_2_rep2","Cortex, 801 spots"),("s5_4_rep2","Kidney, 660 spots")]):
        for j,k in enumerate(M4):
            v=t[(t.scenario==z)&(t.method==k)].sec; y=(1-gi)*5+3-j; x.plot([v.min(),v.max()],[y]*2,color=C[k],lw=1.4); x.scatter(v,[y]*3,s=17,marker=MK[k],color=C[k],ec="white",lw=.4,zorder=3); x.text(v.max()*1.13,y,(f"{v.median():.1f} s" if v.median()<100 else f"{v.median():.0f} s"),va="center",fontsize=6.6,color=SEC)
        x.text(5.6,(1-gi)*5+3.72,n,fontsize=7,fontweight="bold")
    x.set_yticks([5+3-j for j in range(4)]+[3-j for j in range(4)],M4*2,fontsize=6.6); x.set_xscale("log"); x.set_xlim(5.5,600); x.set_ylim(-.6,9.3); x.set_xticks([10,30,100,300],["10","30","100","300"]); x.minorticks_off(); x.set_xlabel("Task run time, three repeats (s, log scale)"); grid(x,"x")
    x=ax[1,1]; dy={"PR-NNLS":7,"NNLS":-7,"RCTD":0,"SpatialDWLS":0}
    for k in M4: q=s[s.method==k].sort_values("spots"); x.plot(q.spots,q.sec,color=C[k],marker=MK[k],ms=5,mec="white",mew=.4,lw=1.5); x.annotate(k,(660,q.sec.iloc[-1]),(6,0),textcoords="offset points",va="center",fontsize=7)
    x.set_yscale("log"); x.set_xticks([165,330,660]); x.set_yticks([10,30,100,300],["10","30","100","300"]); x.minorticks_off(); x.set_xlim(130,850); x.set_xlabel("Number of spots (kidney)"); x.set_ylabel("Task run time (s, log scale)"); grid(x)
    for i,a in enumerate(ax.flat): let(a,"abcd"[i],-.17 if i!=2 else -.26,1.0)
    f.subplots_adjust(hspace=.42,wspace=.32); save(f,"fig7_efficiency")

def figS1():
    h=rd("heldout_metrics.tsv"); f,ax=plt.subplots(3,2,figsize=(7.2,7.4))
    for i,(k,n) in enumerate([("corr","Pearson correlation"),("F1","F1"),("precision","Precision"),("sensitivity","Recall"),("prc","AUPRC"),("roc","AUROC")]): heat(ax.flat[i],h,k,False,n+" (higher is better)"); let(ax.flat[i],"abcdef"[i],-.2,1.03)
    f.subplots_adjust(hspace=.4,wspace=.33); save(f,"figS1_other_metrics")
def figS2():
    d=rd("liver_spot_predictions.tsv.gz"); f,ax=plt.subplots(4,5,figsize=(7.2,4.9)); Z={"Central":"#6a4ce2","Mid":"#d6d6d6","Periportal":"#f7c9ae","Portal":"#d6450c"}
    for r in range(4):
        q=d[d.slice==f"JB0{r+1}"]
        for c,m in enumerate(["zone","NNLS","PR-NNLS","RCTD","SpatialDWLS"]):
            a=ax[r,c]; w=q[q.method==("NNLS" if c==0 else m)]; a.set_aspect(np.sqrt(3)); h=a.scatter(w.col,w.row,c=w.zone.map(Z).tolist() if c==0 else w.Hepatocytes,cmap=None if c==0 else BLUE,vmin=None if c==0 else 0,vmax=None if c==0 else 1,s=2.6,lw=0,rasterized=True); a.invert_yaxis(); a.axis("off")
            if r==0: a.set_title("Zonation" if c==0 else m,fontsize=7.5)
            if c==0: a.text(-.04,.5,f"JB0{r+1}",transform=a.transAxes,rotation=90,va="center",ha="right",fontweight="bold")
    b=f.colorbar(h,ax=ax,fraction=.015,pad=.01); b.outline.set_visible(False); b.set_label("Predicted hepatocyte proportion"); save(f,"figS2_liver_all_slides")
if __name__=="__main__":
    import sys
    for g in (fig1,fig2,fig3,fig4,fig5,fig6,fig7,figS1,figS2):
        if len(sys.argv)<2 or g.__name__ in sys.argv[1:]: g(); print(g.__name__)
