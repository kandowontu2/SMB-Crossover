.setcpu "6502"
.macpack longbranch
R0=$0003
R1=$0004
R2=$0005
R3=$0006
R4=$0007
R5=$0008
R6=$0009
R7=$000a
CurrentBankC=$7da1
OperMode=$0771
FamilyMainCommit=$5fff
DisableScreenFlag=$0775
Mirror_PPUMASK=$077a
Mirror_PPUCTRL=$0779
NmiDisable=$0139
BB_COLD_TRUSTED_CALLER=1
BB_COLD_FIXED_META_D0=1
BB_COLD_SPLIT_MAP=1
BB_COLD_EX_BB_ONLY=1
.include "bubble_bobble_common_cold_1102_v4.inc"
