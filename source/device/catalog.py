"""Model catalogue: the menu items, Character labels and info lines of the filter stages. Single source for the
device builder (build_device.py) and the release documentation (tools/release_facts.py)."""
LP_ITEMS = ["01 Sherman Filterbank", "02 Korg 35 / MS-20", "03 Moog-style Ladder",
            "04 Steiner-Parker", "05 Oberheim SEM", "06 TB-303 Diode Ladder", "07 ARP 2600 (4012)"]
HP_ITEMS = ["01 Sherman Filterbank", "02 Korg 35 / MS-20", "03 Moog 904B HP",
            "04 Steiner-Parker", "05 Oberheim SEM"]
CHAR_LP = ["FEEDBACK", "FB CLIP", "STAGE SAT", "BP BLEND", "NOTCH MORPH", "SQUELCH", "STAGE SAT"]
CHAR_HP = CHAR_LP[:5]
INFO_LP = ["NATIVE 12 + 24 | 36-48 ADD EXT", "NATIVE 12 | 24-48 ADD EXT", "NATIVE 12 TAP + 24 | 36-48 EXT",
           "NATIVE 12 | 24-48 ADD EXT", "NATIVE 12 | 24-48 ADD EXT", "NATIVE 24 - NO 12 | 36-48 EXT",
           "4012 24 - NO 12 | 36-48 EXT"]
INFO_HP = ["NATIVE 12 + 24 | 36-48 ADD EXT", "NATIVE 12 | 24-48 ADD EXT", "904B 24 - NO RES | 36-48 EXT",
           "NATIVE 12 | 24-48 ADD EXT", "NATIVE 12 | 24-48 ADD EXT"]
INFO_HP[3] = "HP INJ: 6dB SKIRT | 24-48 EXT"
BP_ITEMS = ["01 Oberheim SEM", "02 Steiner-Parker", "03 Korg 35 / MS-20", "04 ARP 2600 - derived", "05 EMS VCS3 - derived"]
# hardware each LPF/HPF menu item is built from (README table); "derived" BPF models have no native band-pass
LP_HP_SOURCE = ["Sherman Filterbank 2", "Korg 35 / MS-20 (Mk1 Korg35 and Mk2 LM13600)", "Minimoog Model D ladder (LPF); Moog 904B (HPF)",
                "Steiner-Parker Synthacon", "Oberheim SEM", "Roland TB-303 diode ladder", "ARP 2600 (4012 filter)"]
