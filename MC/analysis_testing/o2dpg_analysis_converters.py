#!/usr/bin/env python3

#
# Select the O2Physics converters needed to read an AO2D with an older data model.
#
# Used when the analysis runs with a newer O2Physics than the one that wrote the AOD,
# e.g. the AnalysisQC in 2-tag MC. Run on the AOD itself (at run time), it prints
# the converters as a pipe prefix ("conv1 ... | conv2 ... | "), or nothing.
#

import sys
import argparse

# (table in the AOD, table the analysis reads, converter command)
# A converter is added only when its input table is present and its output table is not.
CONVERTERS = [
    ("O2collision", "O2collision_001", "o2-analysis-collision-converter --doNotSwap"),
    ("O2bc", "O2bc_001", "o2-analysis-bc-converter"),
    ("O2zdc", "O2zdc_001", "o2-analysis-zdc-converter"),
    ("O2v0_001", "O2v0_002", "o2-analysis-v0converter"),
    ("O2trackextra_001", "O2trackextra_002", "o2-analysis-tracks-extra-v002-converter"),
    ("O2mccollision", "O2mccollision_001", "o2-analysis-mccollision-converter"),
]


def select_converters(table_names):
    """Return the converter commands needed for a set of AOD table names"""
    table_names = set(table_names)
    return [cmd for source, target, cmd in CONVERTERS if source in table_names and target not in table_names]


def get_aod_table_names(input_aod):
    """Return the table names in the first DF_ folder of an AOD (.root, @list.txt or list.txt)"""
    if input_aod.startswith("@"):
        input_aod = input_aod[1:]
    if input_aod.endswith(".txt"):
        with open(input_aod) as f:
            input_aod = f.readline().strip()

    from ROOT import TFile
    if input_aod.startswith("alien://"):
        from ROOT import TGrid
        TGrid.Connect("alien")
    froot = TFile.Open(input_aod, "READ")
    if not froot or froot.IsZombie():
        raise RuntimeError(f"Cannot open {input_aod}")
    for key in froot.GetListOfKeys():
        if key.GetName().startswith("DF_"):
            return [k.GetName() for k in froot.Get(key.GetName()).GetListOfKeys()]
    return []


def get_converters(input_aod):
    return select_converters(get_aod_table_names(input_aod))


def main():
    parser = argparse.ArgumentParser(description="Print the O2Physics converters needed for an AO2D as a pipe prefix")
    parser.add_argument("--aod-file", required=True, help="the AO2D, or a (@)text file listing AO2Ds")
    parser.add_argument("--configuration", help="DPL configuration to pass to each converter")
    args = parser.parse_args()

    try:
        converters = get_converters(args.aod_file)
    except Exception as e:
        # the analysis itself will then report the unreadable or incompatible AOD
        print(f"WARNING: No converters determined for {args.aod_file}: {e}", file=sys.stderr)
        return 0

    if converters:
        print(f"INFO: Adding converters for {args.aod_file}: {', '.join(converters)}", file=sys.stderr)
    config = f" --configuration {args.configuration}" if args.configuration else ""
    print("".join(f"{cmd}{config} | " for cmd in converters), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
