import java.io.BufferedReader;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import neqsim.thermo.system.SystemElectrolyteCPAMM;
import neqsim.thermo.system.SystemElectrolyteCPAstatoil;
import neqsim.thermo.system.SystemInterface;
import neqsim.thermo.system.SystemSrkCPAstatoil;
import neqsim.thermodynamicoperations.ThermodynamicOperations;

/**
 * Review checks for equinor/neqsim#5621, run unchanged against master and the PR build.
 *
 * <p>
 * Prints one CSV row per check: group, case, model, quantity, value. Usage: java MegReviewChecks
 * path/to/pitzer_co2_hydrate_dissociation.csv
 * </p>
 */
public class MegReviewChecks {
  static final double MW_WATER = 0.01801528;
  static final double MW_MEG = 0.06206784;
  static final double MW_TEG = 0.15017;

  interface Factory {
    SystemInterface make(double t, double p);
  }

  static final Factory CPA = (t, p) -> new SystemSrkCPAstatoil(t, p);
  static final Factory ECPA = (t, p) -> new SystemElectrolyteCPAstatoil(t, p);
  static final Factory CPAMM = (t, p) -> new SystemElectrolyteCPAMM(t, p);

  static void row(String group, String name, String model, String quantity, double value) {
    System.out.println(String.format(Locale.ROOT, "%s,%s,%s,%s,%.10g", group, name, model, quantity, value));
  }

  static SystemInterface fluid(Factory f, double t, double p, String[] names, double[] moles) {
    SystemInterface s = f.make(t, p);
    for (int i = 0; i < names.length; i++) {
      s.addComponent(names[i], moles[i]);
    }
    s.setMixingRule(10);
    return s;
  }

  static double hydrate(Factory f, double t, double p, String[] names, double[] moles) {
    try {
      SystemInterface s = fluid(f, t, p, names, moles);
      s.setMultiPhaseCheck(true);
      s.setHydrateCheck(true);
      new ThermodynamicOperations(s).hydrateFormationTemperature();
      return s.getTemperature();
    } catch (Exception e) {
      return Double.NaN;
    }
  }

  static double freezing(Factory f, double t, String[] names, double[] moles) {
    try {
      SystemInterface s = fluid(f, t, 1.01325, names, moles);
      s.setMultiPhaseCheck(true);
      s.setSolidPhaseCheck("water");
      return new ThermodynamicOperations(s).freezingPointTemperatureFlashResult().getTemperature("K");
    } catch (Exception e) {
      return Double.NaN;
    }
  }

  static double bubbleT(Factory f, double t, double p, String[] names, double[] moles) {
    try {
      SystemInterface s = fluid(f, t, p, names, moles);
      new ThermodynamicOperations(s).bubblePointTemperatureFlash();
      return s.getTemperature();
    } catch (Exception e) {
      return Double.NaN;
    }
  }

  /** TP flash; returns mole fraction of species in phase type ("gas" or "aqueous"). */
  static double[] flash(Factory f, double t, double p, String[] names, double[] moles, String[][] ends) {
    SystemInterface s = fluid(f, t, p, names, moles);
    s.setMultiPhaseCheck(true);
    new ThermodynamicOperations(s).TPflash();
    double[] out = new double[ends.length];
    for (int i = 0; i < ends.length; i++) {
      out[i] = s.hasPhaseType(ends[i][0]) ? s.getPhase(ends[i][0]).getComponent(ends[i][1]).getx() : Double.NaN;
    }
    return out;
  }

  static String[] rev(String[] a) {
    String[] r = new String[a.length];
    for (int i = 0; i < a.length; i++) {
      r[i] = a[a.length - 1 - i];
    }
    return r;
  }

  static double[] rev(double[] a) {
    double[] r = new double[a.length];
    for (int i = 0; i < a.length; i++) {
      r[i] = a[a.length - 1 - i];
    }
    return r;
  }

  public static void main(String[] args) throws Exception {
    org.apache.logging.log4j.core.config.Configurator.setRootLevel(org.apache.logging.log4j.Level.OFF);
    System.out.println("group,case,model,quantity,value");
    double nw30 = 0.7 / MW_WATER;
    double nm30 = 0.3 / MW_MEG;

    // 1. Component order (water first and MEG first) and 2. e-CPA vs SRK-CPA parity, water-MEG.
    String[] wm = {"water", "MEG"};
    double[] wm30 = {nw30, nm30};
    String[] hyd = {"methane", "water", "MEG"};
    double[] hyd30 = {5.0, nw30, nm30};
    for (Object[] m : new Object[][] {{"SRK-CPA", CPA}, {"e-CPA", ECPA}, {"CPA-MM", CPAMM}}) {
      Factory f = (Factory) m[1];
      String model = (String) m[0];
      row("order", "freezing 30 wt% MEG", model, "water first T_K", freezing(f, 259.0, wm, wm30));
      row("order", "freezing 30 wt% MEG", model, "MEG first T_K", freezing(f, 259.0, rev(wm), rev(wm30)));
      row("order", "bubble x_w=0.5 101.3 kPa", model, "water first T_K",
          bubbleT(f, 393.5, 1.013, wm, new double[] {0.5, 0.5}));
      row("order", "bubble x_w=0.5 101.3 kPa", model, "MEG first T_K",
          bubbleT(f, 393.5, 1.013, rev(wm), new double[] {0.5, 0.5}));
      row("order", "methane hydrate 30 wt% MEG 78.6 bara", model, "methane-water-MEG T_K",
          hydrate(f, 274.36, 78.6, hyd, hyd30));
      row("order", "methane hydrate 30 wt% MEG 78.6 bara", model, "MEG-water-methane T_K",
          hydrate(f, 274.36, 78.6, rev(hyd), rev(hyd30)));
    }

    // 3. Existing asymmetric pairs: MEG-methane, TEG-methane, TEG-water, TEG-MEG (via Tx rule).
    String[][] gasEnds = {{"gas", "water"}, {"gas", "MEG"}, {"aqueous", "methane"}};
    String[] megGas = {"methane", "water", "MEG"};
    double[] megGasN = {1.0, 0.7, 0.3};
    String[][] tegEnds = {{"gas", "water"}, {"gas", "TEG"}, {"aqueous", "methane"}};
    String[] tegGas = {"methane", "water", "TEG"};
    double[] tegGasN = {1.0, 0.05, 0.95};
    String[][] tmEnds = {{"gas", "water"}, {"gas", "TEG"}, {"gas", "MEG"}, {"aqueous", "methane"}};
    String[] tmGas = {"methane", "water", "TEG", "MEG"};
    double[] tmGasN = {1.0, 0.4, 0.3, 0.3};
    for (Object[] m : new Object[][] {{"SRK-CPA", CPA}, {"e-CPA", ECPA}, {"CPA-MM", CPAMM}}) {
      Factory f = (Factory) m[1];
      String model = (String) m[0];
      double[] a = flash(f, 280.0, 70.0, megGas, megGasN, gasEnds);
      for (int i = 0; i < a.length; i++) {
        row("pairs", "methane/water/MEG flash 280 K 70 bara", model, gasEnds[i][0] + " " + gasEnds[i][1], a[i]);
      }
      double[] b = flash(f, 303.15, 70.0, tegGas, tegGasN, tegEnds);
      for (int i = 0; i < b.length; i++) {
        row("pairs", "TEG contactor methane/water/TEG 303 K 70 bara", model, tegEnds[i][0] + " " + tegEnds[i][1],
            b[i]);
      }
      double[] c = flash(f, 290.0, 50.0, tmGas, tmGasN, tmEnds);
      for (int i = 0; i < c.length; i++) {
        row("pairs", "methane/water/TEG/MEG flash 290 K 50 bara", model, tmEnds[i][0] + " " + tmEnds[i][1], c[i]);
      }
      double[] d = flash(f, 303.15, 70.0, rev(tegGas), rev(tegGasN), tegEnds);
      for (int i = 0; i < d.length; i++) {
        row("pairs", "TEG contactor, reversed order", model, tegEnds[i][0] + " " + tegEnds[i][1], d[i]);
      }
      row("pairs", "TEG-water bubble 1.013 bar x_w=0.2", model, "T_K",
          bubbleT(f, 450.0, 1.013, new String[] {"water", "TEG"}, new double[] {0.2, 0.8}));
    }

    // 4. The 57 CO2 hydrate controls in NaCl and mixed-chloride brines (CPA-MM), as in
    // SystemElectrolyteCPAMMApplicationTest.
    BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(args[0]), StandardCharsets.UTF_8));
    String line;
    int k = 0;
    while ((line = r.readLine()) != null) {
      if (line.startsWith("#") || line.startsWith("source") || line.trim().isEmpty()) {
        continue;
      }
      String[] x = line.split(",");
      double measured = Double.parseDouble(x[7]);
      double water = Double.parseDouble(x[2]) / 100.0;
      double na = Double.parseDouble(x[3]) / 100.0 / 0.05844;
      double kk = Double.parseDouble(x[4]) / 100.0 / 0.07455;
      double ca = Double.parseDouble(x[5]) / 100.0 / 0.11098;
      double mg = Double.parseDouble(x[6]) / 100.0 / 0.09521;
      SystemInterface s = new SystemElectrolyteCPAMM(measured + 2.0, 10.0 * Double.parseDouble(x[8]));
      s.addComponent("CO2", 10.0 * water);
      s.addComponent("water", water / MW_WATER);
      if (na > 0) {
        s.addComponent("Na+", na);
      }
      if (kk > 0) {
        s.addComponent("K+", kk);
      }
      if (ca > 0) {
        s.addComponent("Ca++", ca);
      }
      if (mg > 0) {
        s.addComponent("Mg++", mg);
      }
      s.addComponent("Cl-", na + kk + 2 * ca + 2 * mg);
      s.setMixingRule(10);
      s.setMultiPhaseCheck(true);
      s.setHydrateCheck(true);
      double t;
      try {
        new ThermodynamicOperations(s).hydrateFormationTemperature();
        t = s.getTemperature();
      } catch (Exception e) {
        t = Double.NaN;
      }
      k++;
      row("co2-brine-57", x[1] + "#" + k + " " + x[8] + " MPa", "CPA-MM", "T_K (measured " + measured + ")", t);
    }
    r.close();
  }
}
