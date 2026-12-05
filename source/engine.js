// ===== Moteur de simulation (partagé page + tests) =====
const PROC = {
  four:   {nom:'Four', spH:180, unit:'°C', pvLbl:'Température', K:3, t1:30, t2:0, th:4, integ:false, pv0:20, sp0:20, sp1:200, tsp:5, dist:20, tdist:150, H:300, Ts:0.1, ymin:0, ymax:340, noise:0.5, tsmin:0.1, tsmax:10, tsstep:0.1, lamb:true, dec:1, kmax:8, kstep:0.05, timin:2, timax:120, tdmax:15, umax:100},
  moteur: {nom:'Moteur', spH:800, unit:'tr/min', pvLbl:'Vitesse', K:15, t1:1.2, t2:0.3, th:0.04, integ:false, pv0:0, sp0:0, sp1:1000, tsp:0.5, dist:20, tdist:6, H:12, Ts:0.01, ymin:0, ymax:1700, noise:4, tsmin:0.01, tsmax:0.5, tsstep:0.01, dec:0, kmax:1, kstep:0.005, timin:0.05, timax:6, tdmax:0.6, umax:100},
  cuve:   {nom:'Cuve', spH:40, unit:'%', pvLbl:'Niveau', K:0.01, t1:0, t2:3, th:2, integ:true, pv0:20, sp0:20, sp1:60, tsp:5, dist:30, tdist:200, H:400, Ts:0.1, ymin:0, ymax:100, noise:0.2, tsmin:0.1, tsmax:20, tsstep:0.1, dec:1, kmax:20, kstep:0.1, timin:5, timax:300, tdmax:20, umax:100}
};
function rng(seed){let s=seed%2147483647;if(s<=0)s+=2147483646;return()=>{s=s*16807%2147483647;return(s-1)/2147483646}}
function simulate(p){
  const pr=PROC[p.proc||'four'], N=6000, dt=pr.H/N;
  const nTs=Math.max(1,Math.round((p.Ts||pr.Ts)/dt)), Tc=nTs*dt;
  const nTh=Math.max(0,Math.round(pr.th/dt)), buf=new Float64Array(nTh+1);
  const r=rng(12345); const gauss=()=>{let a=0;for(let i=0;i<6;i++)a+=r();return (a-3)*Math.SQRT2};
  const Kp=p.Kp||0, Ti=p.iOn?p.Ti:Infinity, Td=p.dOn?p.Td:0, Nf=p.N||Infinity;
  const Tf=Td>0&&isFinite(Nf)?Td/Nf:0;
  const lo=0, hi=pr.umax, sat=!!p.sat;
  const hot=p.start==='chaud', spA=hot?pr.spH:pr.sp0, u0=hot&&!pr.integ?(pr.spH-pr.pv0)/pr.K:0;
  let spc=spA,x1=hot?pr.spH-pr.pv0:0,x2=u0,I=u0,D=0,P=0,u=u0,uu=u0,e=0,meas=pr.pv0+x1,xprev=null,area=0,slope=0,frozen=false,anyFrozen=false,div=false,bi=0;
  buf.fill(u0);
  const cyc=[];const out={cyc,t:[],spc:[],sp:[],pv:[],pvT:[],u:[],uu:[],P:[],I:[],D:[],e:[],A:[],sl:[],fz:[],dt:dt*10,Tc,pr};
  for(let k=0;k<=N;k++){
    const t=k*dt, sp=t>=pr.tsp?(p.sp1??pr.sp1):spA;
    const dist=p.door&&t>=pr.tdist?pr.dist:0;
    const pvT=pr.pv0+x1;
    if(k%nTs===0){
      meas=pvT+(p.noise?pr.noise*gauss():0);
      e=sp-meas;spc=sp;
      if(p.manual!=null){u=uu=t>=pr.tsp?p.manual:u0;P=D=0;I=u}
      else{
        P=Kp*e;
        const xd=p.dOnPV?-meas:e;
        if(Td>0){
          if(xprev===null)xprev=xd;
          D=(Tf*D+Kp*Td*(xd-xprev))/(Tf+Tc);
          slope=D/(Kp*Td||1);
        }else{D=0;slope=xprev===null?0:(xd-xprev)/Tc}
        xprev=xd;
        let In=I;
        if(isFinite(Ti)&&Ti>0){In=I+Kp/Ti*e*Tc}
        uu=P+In+D;frozen=false;
        if(sat&&p.aw&&((uu>hi&&e>0)||(uu<lo&&e<0))&&isFinite(Ti)){In=I;uu=P+I+D;frozen=true;anyFrozen=true}
        I=In;area+=e*Tc;
        u=sat?Math.min(hi,Math.max(lo,uu)):uu;
      }
      if(p.full)cyc.push([t,sp,meas,e,P,I,D,uu,u,frozen?1:0]);
    }
    if(k%10===0){
      out.t.push(t);out.spc.push(spc);out.sp.push(sp);out.pv.push(meas);out.pvT.push(pvT);out.u.push(u);out.uu.push(uu);
      out.P.push(P);out.I.push(I);out.D.push(D);out.e.push(e);out.A.push(area);out.sl.push(slope);out.fz.push(frozen?1:0);
    }
    // procédé
    let v;
    if(nTh>0){v=buf[bi];buf[bi]=u;bi=(bi+1)%nTh}else v=u;
    if(pr.t2>0)x2+=dt/pr.t2*(v-x2);else x2=v;
    if(!div){
      if(pr.integ)x1+=dt*pr.K*(x2-dist);else x1+=dt/pr.t1*(pr.K*(x2-dist)-x1);
      if(!isFinite(x1)||Math.abs(x1)>1e6){div=true}
    }
  }
  out.div=div;out.anyFrozen=anyFrozen;out.y0=pr.pv0+(hot?pr.spH-pr.pv0:0);out.spA=spA;out.u0=u0;
  return out;
}
function metrics(R,p){
  const pr=R.pr, t=R.t, y=R.pvT, n=t.length;
  const t0=pr.tsp, t1=p.door?pr.tdist:pr.H;
  const idx=tt=>Math.min(n-1,Math.max(0,Math.round(tt/R.dt)));
  const i0=idx(t0), i1=idx(t1)-1;
  const sp=p.sp1??pr.sp1, amp=sp-R.spA;
  const tail=Math.max(3,Math.round((t1-t0)*0.04/R.dt));
  let s=0;for(let i=i1-tail;i<=i1;i++)s+=y[i];const yinf=s/(tail+1);
  let ymax=-1e9;for(let i=i0;i<=i1;i++)ymax=Math.max(ymax,y[i]);
  const ch=yinf-R.y0;
  const ov=Math.abs(ch)>1e-9?Math.max(0,(ymax-yinf)/ch*100):0;
  const band=0.05*Math.abs(ch);let last=-1;
  for(let i=i0;i<=i1;i++)if(Math.abs(y[i]-yinf)>band)last=i;
  const tr=last<0?0:(last>=i1-tail-2?null:t[last]-t0);
  // oscillation : comparer amplitude crête-crête sur deux tranches
  const L=t1-t0, a1=idx(t0+0.4*L), a2=idx(t0+0.7*L);
  const pp=(i,j)=>{let mn=1e9,mx=-1e9;for(let k=i;k<=j;k++){mn=Math.min(mn,y[k]);mx=Math.max(mx,y[k])}return mx-mn};
  const ppA=pp(a1,a2), ppB=pp(a2,i1);
  let osc='amortie';
  if(R.div)osc='instable';
  else if(ppB>0.03*Math.abs(amp)){const rt=ppB/(ppA||1e-9);osc=rt>1.15?'instable':rt>0.85?'entretenue':'amortie'}
  // période : passages ascendants par yinf sur la 2e moitié
  let cr=[];const m0=idx(t0+0.3*L);
  let mean=0;for(let i=m0;i<=i1;i++)mean+=y[i];mean/=(i1-m0+1);
  for(let i=m0+1;i<=i1;i++)if(y[i-1]<mean&&y[i]>=mean)cr.push(t[i-1]+(mean-y[i-1])/(y[i]-y[i-1])*R.dt);
  const per=cr.length>=3?(cr[cr.length-1]-cr[0])/(cr.length-1):null;
  // perturbation
  let dmax=null,dend=null;
  if(p.door){const j0=idx(pr.tdist),j1=n-1;dmax=0;for(let i=j0;i<=j1;i++)dmax=Math.max(dmax,sp-y[i]);let ss=0;const tl=Math.round(0.04*(pr.H-pr.tdist)/R.dt);for(let i=j1-tl;i<=j1;i++)ss+=y[i];dend=sp-ss/(tl+1)}
  // agitation de la commande : écart-type de u sur la fin de la fenêtre
  const g0=idx(t1-0.25*L);let mu=0,c=0;for(let i=g0;i<=i1;i++){mu+=R.u[i];c++}mu/=c;let v=0;for(let i=g0;i<=i1;i++)v+=(R.u[i]-mu)**2;const ustd=Math.sqrt(v/c);
  let umx=-1e9;for(let i=0;i<n;i++)umx=Math.max(umx,R.u[i]);
  let Imx=-1e9;for(let i=0;i<n;i++)Imx=Math.max(Imx,R.I[i]);
  let iae=0;for(let i=i0;i<n;i++)iae+=Math.abs(sp-y[i])*R.dt;
  return {yinf,err:sp-yinf,ov,tr,osc,per,dmax,dend,ustd,umx,Imx,iae,ymax};
}
if(typeof module!=='undefined')module.exports={PROC,simulate,metrics};
