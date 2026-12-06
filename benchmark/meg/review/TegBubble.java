import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.List;
import java.util.Locale;
import neqsim.thermo.system.SystemElectrolyteCPAstatoil;
import neqsim.thermo.system.SystemInterface;
import neqsim.thermo.system.SystemSrkCPAstatoil;
import neqsim.thermodynamicoperations.ThermodynamicOperations;

/** Bubble temperatures of water + TEG at the measured pressure, SRK-CPA and e-CPA. */
public class TegBubble {
  public static void main(String[] a) throws Exception {
    org.apache.logging.log4j.core.config.Configurator.setRootLevel(org.apache.logging.log4j.Level.OFF);
    List<String> lines = Files.readAllLines(Paths.get(a[0]));
    System.out.println("x_water,T_meas,srk_cpa,e_cpa");
    for (String l : lines.subList(1, lines.size())) {
      String[] f = l.split(",");
      double p = Double.parseDouble(f[0]) / 100.0;
      double x = Double.parseDouble(f[1]);
      double t = Double.parseDouble(f[2]);
      double[] out = new double[2];
      for (int m = 0; m < 2; m++) {
        SystemInterface s = m == 0 ? new SystemSrkCPAstatoil(t, p) : new SystemElectrolyteCPAstatoil(t, p);
        s.addComponent("water", x);
        s.addComponent("TEG", 1 - x);
        s.setMixingRule(10);
        try {
          new ThermodynamicOperations(s).bubblePointTemperatureFlash();
          out[m] = s.getTemperature();
        } catch (Exception e) {
          out[m] = Double.NaN;
        }
      }
      System.out.println(String.format(Locale.ROOT, "%s,%s,%.4f,%.4f", f[1], f[2], out[0], out[1]));
    }
  }
}
