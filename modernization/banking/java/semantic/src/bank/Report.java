package bank;

import java.math.BigDecimal;
import java.math.BigInteger;
import java.math.RoundingMode;
import java.util.regex.Pattern;

/** Report lines in the legacy layouts: COBOL edited PICTUREs with MOVE semantics, trailing blanks dropped. */
public final class Report {
    static final String COUNT = "Z,ZZZ,ZZ9", AMOUNT = "-Z,ZZZ,ZZZ,ZZZ,ZZ9.99", REMAINDER = "-Z,ZZZ,ZZ9.999999";
    private static final Pattern REPEAT = Pattern.compile("(.)\\((\\d+)\\)");

    private Report() {}

    /** Format with a PICTURE such as -Z,ZZZ,ZZ9.99, +9(11).99 or .9(5); excess digits are dropped, not rounded. */
    static String edit(BigDecimal value, String picture) {
        String pic = REPEAT.matcher(picture).replaceAll(m -> m.group(1).repeat(Integer.parseInt(m.group(2))));
        char sign = pic.charAt(0) == '+' || pic.charAt(0) == '-' ? pic.charAt(0) : ' ';
        String body = sign == ' ' ? pic : pic.substring(1);
        int places = body.contains(".") ? body.length() - body.indexOf('.') - 1 : 0;
        int slots = (int) body.chars().filter(c -> c == 'Z' || c == '9').count();
        BigInteger units = value.abs().movePointRight(places).setScale(0, RoundingMode.DOWN).toBigInteger()
                .mod(BigInteger.TEN.pow(slots));
        String digits = "0".repeat(slots - units.toString().length()) + units;
        StringBuilder out = new StringBuilder();
        if (value.signum() < 0 && sign != ' ') out.append('-');
        else if (sign == '+') out.append('+');
        else if (sign == '-') out.append(' ');
        boolean significant = false;
        int d = 0;
        for (char c : body.toCharArray()) {
            if (c == 'Z' || c == '9') {
                char digit = digits.charAt(d++);
                significant |= digit != '0' || c == '9';
                out.append(significant ? digit : ' ');
            } else if (c == ',') {
                out.append(significant ? ',' : ' ');
            } else {
                significant = true;
                out.append('.');
            }
        }
        return out.toString();
    }

    static String edit(long value, String picture) {
        return edit(BigDecimal.valueOf(value), picture);
    }

    static String line(String... parts) {
        return String.join("", parts).stripTrailing();
    }

    static String counted(String label, int n) {
        return line(Text.pad(label, 20), edit(n, COUNT));
    }

    static String money(String label, BigDecimal v) {
        return line(Text.pad(label, 20), edit(v, AMOUNT));
    }

    static String sub(String label, BigDecimal v) {
        return line(Text.pad(label, 20), edit(v, REMAINDER));
    }

    /** Number of errors after a 30-column label. */
    static String errors(String label, int n) {
        return line(Text.pad(label, 30), edit(n, "ZZ,ZZ9"));
    }

    static String check(String label, boolean ok) {
        return line(Text.pad(label, 30), ok ? "PASS" : "FAIL");
    }
}
