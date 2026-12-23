"""`make bench`: run every benchmark and write results/*.csv.

`--limit N` runs a quick check on N questions per dataset and writes nothing,
so partial numbers never end up in results/.
"""

import argparse
import sys

from bench import retrieval
from bench.datasets import Dataset, scifact, squad_v1
from bench.results import print_table, write_csv, write_environment

SQUAD_QUESTIONS = 500


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m bench")
    parser.add_argument("--limit", type=int, help="questions per dataset, for a quick dry run")
    args = parser.parse_args()

    def take(dataset: Dataset, n: int) -> Dataset:
        return dataset.sample(args.limit or n)

    rows = retrieval.run([take(squad_v1(), SQUAD_QUESTIONS), take(scifact(), 300)])
    print_table(rows)
    if not args.limit:
        write_csv("retrieval.csv", rows)
        write_environment(llm="not used")
    return 0


if __name__ == "__main__":
    sys.exit(main())
