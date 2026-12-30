package bank;

import bank.Domain.Account;
import bank.Domain.Control;
import bank.Domain.Customer;
import bank.Domain.Entry;
import bank.Domain.SysCtl;
import bank.Domain.Transaction;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Function;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/** Persistent data: one tab-separated text file per dataset; a generation group is numbered files, oldest first. */
public final class Store {
    static final Map<String, Integer> LIMITS = Map.of("hist", 40, "acctbk", 5, "custbk", 5);
    private final Path root;

    Store(Path root) {
        this.root = root;
        io(() -> Files.createDirectories(root));
    }

    private interface Io<T> {
        T run() throws IOException;
    }

    private static <T> T io(Io<T> action) {
        try {
            return action.run();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    // ---------- record <-> fields ----------
    static String[] fields(Account a) {
        return new String[] {a.no, a.customer, a.type, a.status, a.balance.toPlainString(), a.overdraftLimit.toPlainString(),
            a.creditRate.toPlainString(), a.overdraftRate.toPlainString(), a.accruedCredit.toPlainString(),
            a.accruedDebit.toPlainString(), a.statementOpening.toPlainString(), a.lastActivity, a.feeDate};
    }

    static Account account(String[] f) {
        Account a = new Account();
        a.no = f[0]; a.customer = f[1]; a.type = f[2]; a.status = f[3];
        a.balance = new BigDecimal(f[4]); a.overdraftLimit = new BigDecimal(f[5]);
        a.creditRate = new BigDecimal(f[6]); a.overdraftRate = new BigDecimal(f[7]);
        a.accruedCredit = new BigDecimal(f[8]); a.accruedDebit = new BigDecimal(f[9]);
        a.statementOpening = new BigDecimal(f[10]); a.lastActivity = f[11]; a.feeDate = f[12];
        return a;
    }

    static String[] fields(Customer c) {
        return new String[] {c.id, c.status, c.name, c.address[0], c.address[1], c.address[2]};
    }

    static Customer customer(String[] f) {
        Customer c = new Customer();
        c.id = f[0]; c.status = f[1]; c.name = f[2];
        c.address = new String[] {f[3], f[4], f[5]};
        return c;
    }

    static String[] fields(Transaction t) {
        return new String[] {t.card, Integer.toString(t.seq), Boolean.toString(t.duplicate), t.reason};
    }

    static Transaction transaction(String[] f) {
        Transaction t = new Transaction(f[0], Integer.parseInt(f[1]));
        t.duplicate = Boolean.parseBoolean(f[2]);
        t.reason = f[3];
        return t;
    }

    static String[] fields(Entry e) {
        return new String[] {e.date(), e.account(), Integer.toString(e.seq()), e.type(), e.amount().toPlainString(),
            e.balance().toPlainString(), e.tranId(), e.narrative(), e.leg()};
    }

    static Entry entry(String[] f) {
        return new Entry(f[0], f[1], Integer.parseInt(f[2]), f[3], new BigDecimal(f[4]), new BigDecimal(f[5]), f[6], f[7], f[8]);
    }

    static String[] fields(Control c) {
        return Stream.of(Stream.of(c.job(), c.date()), c.counts().stream().map(String::valueOf),
                c.amounts().stream().map(BigDecimal::toPlainString), Stream.of(c.remainder().toPlainString()))
                .flatMap(Function.identity()).toArray(String[]::new);
    }

    static Control control(String[] f) {
        List<Integer> counts = Arrays.stream(f, 2, 6).map(Integer::valueOf).toList();
        return new Control(f[0], f[1], counts, List.of(new BigDecimal(f[6]), new BigDecimal(f[7])), new BigDecimal(f[8]));
    }

    // ---------- files ----------
    private Path path(String name) {
        return root.resolve(name + ".tsv");
    }

    <T> List<T> read(String name, Function<String[], T> decode) {
        return readFile(path(name), decode);
    }

    /** The records of a file, mutable; none when it does not exist. */
    private static <T> List<T> readFile(Path p, Function<String[], T> decode) {
        if (!Files.exists(p)) return new ArrayList<>();
        return io(() -> Files.readAllLines(p)).stream().map(l -> decode.apply(l.split("\t", -1)))
                .collect(Collectors.toCollection(ArrayList::new));
    }

    <T> void write(String name, Collection<T> records, Function<T, String[]> encode) {
        writeFile(path(name), records, encode);
    }

    private static <T> void writeFile(Path p, Collection<T> records, Function<T, String[]> encode) {
        io(() -> Files.write(p, records.stream().map(r -> String.join("\t", encode.apply(r))).toList()));
    }

    void delete(String... names) {
        for (String n : names) io(() -> Files.deleteIfExists(path(n)));
    }

    // ---------- typed datasets ----------
    /** Records keyed in mainframe collating order. */
    static <T> TreeMap<String, T> keyed(List<T> records, Function<T, String> key) {
        TreeMap<String, T> m = new TreeMap<>(Text.COLLATION);
        records.forEach(r -> m.put(key.apply(r), r));
        return m;
    }

    TreeMap<String, Account> accounts() {
        return keyed(read("accounts", Store::account), a -> a.no);
    }

    void saveAccounts(Map<String, Account> m) {
        write("accounts", m.values(), Store::fields);
    }

    TreeMap<String, Customer> customers() {
        return keyed(read("customers", Store::customer), c -> c.id);
    }

    void saveCustomers(Map<String, Customer> m) {
        write("customers", m.values(), Store::fields);
    }

    SysCtl sysctl() {
        List<SysCtl> l = read("sysctl", f -> new SysCtl(f[0], f[1], optional(f, 2), optional(f, 3), optional(f, 4), optional(f, 5)));
        return l.isEmpty() ? new SysCtl("", "", "") : l.getFirst();
    }

    /** A field that older control records do not have: blank. */
    private static String optional(String[] f, int i) {
        return i < f.length ? f[i] : "";
    }

    void saveSysctl(SysCtl c) {
        write("sysctl", List.of(c), x -> new String[] {x.last(), x.open(), x.stage(), x.reconciled(), x.statements(),
                x.exceptions()});
    }

    List<Transaction> transactions(String name) {
        return read(name, Store::transaction);
    }

    void saveTransactions(String name, List<Transaction> l) {
        write(name, l, Store::fields);
    }

    List<Entry> entries(String name) {
        return read(name, Store::entry);
    }

    void saveEntries(String name, List<Entry> l) {
        write(name, l, Store::fields);
    }

    Control control(String name) {
        List<Control> l = read(name, Store::control);
        return l.isEmpty() ? Control.EMPTY : l.getFirst();
    }

    void saveControl(String name, Control c) {
        write(name, List.of(c), Store::fields);
    }

    // ---------- generation groups ----------
    private List<Path> generationFiles(String group) {
        return io(() -> {
            try (Stream<Path> s = Files.list(root)) {
                return s.filter(p -> p.getFileName().toString().matches("gdg-" + group + "\\.G\\d{4}\\.tsv"))
                        .sorted(Comparator.comparing(Path::toString)).toList();
            }
        });
    }

    <T> List<List<T>> generations(String group, Function<String[], T> decode) {
        return generationFiles(group).stream().map(p -> readFile(p, decode)).toList();
    }

    <T> void addGeneration(String group, Collection<T> records, Function<T, String[]> encode) {
        List<Path> files = generationFiles(group);
        int next = files.isEmpty() ? 1 : Integer.parseInt(files.getLast().getFileName().toString().replaceAll("\\D", "")) + 1;
        writeFile(root.resolve("gdg-%s.G%04d.tsv".formatted(group, next)), records, encode);
        List<Path> all = generationFiles(group);
        for (Path old : all.subList(0, Math.max(0, all.size() - LIMITS.get(group)))) io(() -> Files.deleteIfExists(old));
    }
}
