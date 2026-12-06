import sys, cpa_meg as m, jpype
m.start()
J=lambda n: jpype.JClass(n)
def hyd(cls,P,meg,nacl,oil=False,salt=True):
    f=J(cls)(278.15,P)
    for c,n in (("methane",40.0),("ethane",4.0),("propane",2.0)): f.addComponent(c,n)
    if oil: f.addComponent("n-heptane",4.0); f.addComponent("nC10",4.0)
    f.addComponent("water",55.508)
    if meg: f.addComponent("MEG",meg/(1-meg)*1000/62.06784)
    if salt and nacl:
        n=nacl/(1-nacl)*1000/58.4428; f.addComponent("Na+",n); f.addComponent("Cl-",n)
    f.setMixingRule(10); f.setMultiPhaseCheck(True)
    o=J("neqsim.thermodynamicoperations.ThermodynamicOperations")(f)
    if oil: o.TPflash()
    f.setHydrateCheck(True)
    try:
        o.hydrateFormationTemperature(); return f.getTemperature()-273.15
    except Exception:
        return float('nan')
if len(sys.argv)>1 and sys.argv[1]=="previous": m.set_pair(-0.115,0,0,None)
rows=[(100,0,0,False),(100,0.2,0,False),(100,0.2,0.05,False),(200,0.2,0.05,False),(100,0.3,0.03,False),(200,0.3,0.03,False),(100,0.4,0.05,False),(200,0.4,0.05,False),(100,0.3,0.03,True)]
for P,meg,nacl,oil in rows:
    mm=hyd("neqsim.thermo.system.SystemElectrolyteCPAMM",P,meg,nacl,oil)
    ec=hyd("neqsim.thermo.system.SystemElectrolyteCPAstatoil",P,meg,nacl,oil)
    cp=hyd("neqsim.thermo.system.SystemSrkCPAstatoil",P,meg,0,oil,salt=False) if nacl==0 else float('nan')
    print(f"{P} {'oil' if oil else '   '} MEG {meg*100:.0f} NaCl {nacl*100:.1f}: MM {mm:.2f} eCPA {ec:.2f} CPA {cp:.2f}")
