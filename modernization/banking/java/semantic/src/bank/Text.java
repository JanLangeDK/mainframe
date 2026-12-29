package bank;

import java.nio.charset.Charset;
import java.util.Arrays;
import java.util.Comparator;

/** Card fields, the COBOL NUMERIC class test and the mainframe (EBCDIC) collating sequence. */
public final class Text {
    private static final Charset EBCDIC = Charset.forName("IBM037");

    /** Letters sort before digits, as on MVS. */
    public static final Comparator<String> COLLATION = (a, b) -> Arrays.compare(a.getBytes(EBCDIC), b.getBytes(EBCDIC));

    private Text() {}

    public static boolean numeric(String s) {
        return !s.isEmpty() && s.chars().allMatch(c -> c >= '0' && c <= '9');
    }

    public static String pad(String s, int width) {
        return s.length() > width ? s.substring(0, width) : s + " ".repeat(width - s.length());
    }

    public static String card(String line) {
        return pad(line, 80);
    }
}
