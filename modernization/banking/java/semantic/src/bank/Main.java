package bank;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Banking batch jobs, Java semantic modernization. Contract: modernization/banking/CONTRACT.md.
 * Usage: bank.Main JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...
 */
public final class Main {
    private Main() {}

    public static void main(String[] args) throws IOException {
        var job = Jobs.ALL.get(args[0]);
        if (job == null) {
            System.err.println("unknown job " + args[0]);
            System.exit(5);
        }
        String data = "", date = "";
        Map<String, String> sets = new HashMap<>();
        Map<String, List<String>> files = new HashMap<>();
        for (int i = 1; i + 1 < args.length; i += 2) {
            String[] kv = args[i + 1].split("=", 2);
            switch (args[i]) {
                case "--data" -> data = args[i + 1];
                case "--date" -> date = args[i + 1];
                case "--set" -> sets.put(kv[0], kv[1]);
                case "--file" -> files.put(kv[0], Files.exists(Path.of(kv[1])) ? Files.readAllLines(Path.of(kv[1])) : List.of());
                default -> {
                    System.err.println("unknown option " + args[i]);
                    System.exit(5);
                }
            }
        }
        Jobs.Result res = job.apply(new Jobs.Args(new Store(Path.of(data)), date, sets, files));
        res.log.forEach(System.err::println);
        res.abends.forEach(c -> System.err.println("ABEND " + c));
        res.notExecuted.forEach(s -> System.err.println("NOT EXECUTED " + s));
        if (!res.lines.isEmpty()) System.out.print(String.join("\n", res.lines) + "\n");
        System.out.flush();
        System.exit(res.rc);
    }
}
