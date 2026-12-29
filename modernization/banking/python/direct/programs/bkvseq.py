"""BKVSEQ: number the transaction cards in input order (WORK-TRAN, sequence from 1)."""
import records


def main(io) -> int:
    wt = records.new("WORKTRN")
    io.output("WORKOUT")
    seq = 0
    for card in io.input("TRANIN"):
        wt["WT-TRAN"] = card.decode("ascii")
        seq += 1
        wt["WT-SEQ"] = seq
        wt["WT-DUP"] = " "
        wt["WT-REASON"] = " "
        io.write("WORKOUT", wt.bytes())
    return 0
