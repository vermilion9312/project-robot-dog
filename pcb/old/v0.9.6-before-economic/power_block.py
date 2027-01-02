"""Electrical and package inputs for the integrated 3S power section.

Coordinates are mm, viewed from above, +X right, +Y down. Parts contain the
actual package-pin order. Empty string denotes an intentional no-connect.
"""

# TI RPA0010A, drawing 4224047/A, p.32. Pad 8 includes three east fingers.
# The board writer must replace the rectangular pad 8 with rpa8_polygon or
# combine the base rectangle and rpa8_fingers into one common copper shape.
rpa_pads = [
    (1,-1.4,-.75,.60,.25), (2,-1.4,-.25,.60,.25),
    (3,-1.4, .25,.60,.25), (4,-1.4, .75,.60,.25),
    (5,-.93,1.4,.25,.60), (6,.37,.85,.25,1.70),
    (7,.87,1.4,.25,.60), (8,.95,-.65,.40,2.10),
    (9,-.21,-.65,.40,2.10), (10,-.93,-1.4,.25,.60),
]
rpa8_fingers = [(8,1.42,y,.58,.25) for y in (-.75,-.25,.25)]
rpa8_polygon = [
    (.75,-1.7),(1.15,-1.7),(1.15,-.875),(1.71,-.875),
    (1.71,-.625),(1.15,-.625),(1.15,-.375),(1.71,-.375),
    (1.71,-.125),(1.15,-.125),(1.15,.125),(1.71,.125),
    (1.71,.375),(1.15,.375),(1.15,.4),(.75,.4),
]

# Infineon BSC010N04LS6 Fig. 2. Source and drain lands split for pin
# identification. EP 9 denotes the exposed drain area. Verify stencil before fab.
tdson_pads = [
    (1,-1.905,2.7975,.78,1.055), (2,-.635,2.7975,.78,1.055),
    (3,.635,2.7975,.78,1.055), (4,1.905,2.7975,.50,1.055),
    (5,1.905,-2.925,.60,.80), (6,.635,-2.925,.60,.80),
    (7,-.635,-2.925,.60,.80), (8,-1.905,-2.925,.60,.80),
    (9,0,-.585,4.41,3.43),
]

parts = []


def add(ref, mpn, pkg, value, nets, section):
    parts.append(dict(ref=ref, mpn=mpn, pkg=pkg, value=value, nets=nets, section=section))
    if ref.startswith('L'):
        parts[-1]['lcsc'] = {'FEXU0660S3R3MGS': 'C49232926', 'FEXU0660S100MGS': 'C56308145'}[mpn]


def resistor(n, code, value, start, end, section):
    add(f'R{n}', '0603WAF'+code+'T5E', 'R0603', value, [start, end], section)


caps = {
    '100nF': ('CC0603KRX7R9BB104', 'C0603'),
    '1uF': ('CL10A105KB8NNNC', 'C0603'),
    '10nF': ('CL10B103KB8NNNC', 'C0603'),
    '10uF 50V': ('GRM32ER71H106KA12L', 'C1210'),
    '22uF 25V': ('GRM32ER71E226KE15L', 'C1210'),
    '47nF': ('CL10B473KB8NNNC', 'C0603'),
    '150pF': ('CL10C151JB8NNNC', 'C0603'),
    '68pF': ('CL10C680JB8NNNC', 'C0603'),
}


def cap(n, value, start, end, section):
    mpn, pkg = caps[value]
    add(f'C{n}', mpn, pkg, value, [start, end], section)


G = 'GND'
VIN = 'VBAT_PROTECTED'
EN = 'BUCK_EN'
L5 = 'LOGIC_5V'
V3 = 'POWER_3V3'

# External: protected 3S pack, main fuse and user disconnect upstream of J20.
# LM74700-Q1 VCAP, GND, EN, CATHODE, GATE, ANODE. Raw input enters source.
s = 'INPUT'
add('J20', 'XT60PB-M', 'XT60PB-M', 'BAT 3S IN', ['VBAT_RAW', G], s)
add('U20', 'LM74700QDBVRQ1', 'SOT23-6', 'LM74700-Q1',
    ['RB_VCAP', G, 'VBAT_RAW', 'SHUNT_HI', 'RB_GATE', 'VBAT_RAW'], s)
add('Q20', 'BSC010N04LS6ATMA1', 'TDSON8', 'BSC010N04LS6',
    ['VBAT_RAW'] * 3 + ['RB_GATE'] + ['SHUNT_HI'] * 5, s)
cap(100, '100nF', 'RB_VCAP', 'VBAT_RAW', s)
cap(101, '100nF', 'VBAT_RAW', G, s)
add('D20', 'SMAJ15A-13-F', 'SMA', 'SMAJ15A', ['SHUNT_HI', G], s)

# Both window-comparator outputs are open-drain and inhibit all five bucks.
# Hardware UV hysteresis is provided by R103. The pack BMS remains mandatory.
add('U21', 'TPS3700DDCR', 'SOT23-6', 'TPS3700',
    [EN, G, 'BAT_UV', 'BAT_OV', 'MON_VDD', EN], s)
resistor(100, '3301', '3.3k', VIN, 'MON_VDD', s)
add('D21', 'BZT52C12-7-F', 'SOD123', '12V Zener', ['MON_VDD', G], s)
cap(102, '100nF', 'MON_VDD', G, s)
resistor(101, '2673', '267k', VIN, 'BAT_UV', s)
resistor(102, '1002', '10k', 'BAT_UV', G, s)
resistor(103, '1004', '1M', EN, 'BAT_UV', s)
resistor(104, '3163', '316k', VIN, 'BAT_OV', s)
resistor(105, '1002', '10k', 'BAT_OV', G, s)
resistor(106, '2202', '22k', VIN, EN, s)
resistor(118, '8201', '8.2k', EN, G, s)
cap(103, '100nF', EN, G, s)

# Equal-length Kelvin connections from the two ends of the complete shunt bank.
s = 'SENSE'
for n in range(107,111):
    add(f'R{n}', 'RTT25R010FTE', 'R2512', '10mR 1W', ['SHUNT_HI', VIN], s)
add('U22', 'AP2112K-3.3TRG1', 'SOT23-5', 'AP2112K-3.3', [L5, G, L5, '', V3], s)
cap(104, '1uF', L5, G, s)
cap(105, '1uF', V3, G, s)
add('U23', 'INA180A1IDBVR', 'SOT23-5', 'INA180A1',
    ['CURRENT_SENSE', G, 'SHUNT_HI', VIN, V3], s)
cap(106, '100nF', V3, G, s)
for n,a,b in [(111,VIN,'VB_DIV1'), (112,'VB_DIV1','VB_DIV2'),
              (113,'VB_DIV2','VB_DIV3'), (114,'VB_DIV3',G)]:
    resistor(n, '1003', '100k', a, b, s)
cap(107, '10nF', 'VB_DIV3', G, s)
add('U24', 'TLV9001IDBVR', 'SOT23-5', 'TLV9001',
    ['VBAT_SENSE', G, 'VB_DIV3', 'VBAT_SENSE', V3], s)
cap(108, '100nF', V3, G, s)

s = 'LOGIC'
add('U25', 'TPS54302DDCR', 'SOT23-6', 'TPS54302',
    [G, 'V5_SW', VIN, 'V5_FB', EN, 'V5_BOOT'], s)
add('L5', 'FEXU0660S100MGS', 'FEXU0660S', '10uH', ['V5_SW', L5], s)
cap(109, '10uF 50V', VIN, G, s)
cap(110, '22uF 25V', L5, G, s)
cap(111, '22uF 25V', L5, G, s)
cap(112, '100nF', 'V5_BOOT', 'V5_SW', s)
cap(113, '68pF', L5, 'V5_FB', s)
resistor(115, '1003', '100k', L5, 'V5_FB', s)
resistor(116, '1332', '13.3k', 'V5_FB', 'V5_TRIM', s)
resistor(117, '2700', '270R', 'V5_TRIM', G, s)

# PG outputs share the MCU's existing R27 pull-up. Sense before each branch fuse.
for i,s in enumerate(['FL','FR','RL','RR']):
    sw,fb,ss,boot,mode,out=[s+'_'+n for n in ['SW','VFB','SS','BOOT','MODE','VREG']]
    cable='SERVO_6V_'+s
    add('U'+str(26+i), 'TPS56837RPAR', 'RPA10', 'TPS56837',
        [EN, fb, G, 'PWR_FAULT_N', ss, sw, boot, VIN, G, mode], s)
    add('L'+str(i+1), 'FEXU0660S3R3MGS', 'FEXU0660S', '3.3uH', [sw, out], s)
    add('F'+str(i+1), '0451010.MRL', 'F2410', '10A', [out, cable], s)
    # The fused rail feeds three individual servo connectors on sheet 02.
    r=120+3*i
    resistor(r, '9102', '91k', out, fb, s)
    resistor(r+1, '1002', '10k', fb, G, s)
    resistor(r+2, '1623', '162k', mode, G, s)
    c=120+8*i
    for n in (c,c+1):
        cap(n, '10uF 50V', VIN, G, s)
    for n in (c+2,c+3,c+4):
        cap(n, '22uF 25V', out, G, s)
    cap(c+5, '100nF', boot, sw, s)
    cap(c+6, '47nF', ss, G, s)
    cap(c+7, '150pF', out, fb, s)
