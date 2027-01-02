"""Integrated head interface. Each nets list is in physical pin order; '' marks NC."""

parts = []


def add(ref, mpn, pkg, value, nets, section="HEAD"):
    parts.append(dict(ref=ref, mpn=mpn, pkg=pkg, value=value, nets=nets, section=section))


# J9 signal names refer to the STM32 side. The XIAO is the head I2C controller.
add("J9", "22035065", "5267-06A", "XIAO",
    ["XIAO_5V", "GND", "HEAD_UART_TX", "HEAD_UART_RX", "HEAD_SDA", "HEAD_SCL"])
add("D2", "1N5819HW-7-F", "SOD123", "1A 40V", ["XIAO_5V", "LOGIC_5V"])  # K, A
add("U11", "AP2112K-3.3TRG1", "SOT23-5", "AP2112K-3.3",
    ["LOGIC_5V", "GND", "LOGIC_5V", "", "HEAD_3V3"])

for n, rail, value in [
    (30, "HEAD_3V3", "100nF"),    # U10 VCC
    (31, "LOGIC_5V", "1uF"),      # U11 IN
    (32, "HEAD_3V3", "1uF"),      # U11 OUT
    (33, "XIAO_5V", "10uF"),      # J9
    (34, "HEAD_3V3", "1uF"),      # J12
    (35, "HEAD_3V3", "1uF"),      # J13
    (36, "HEAD_3V3", "10uF"),     # J14-J16
]:
    mpn = {"100nF": "CC0603KRX7R9BB104", "1uF": "CL10A105KB8NNNC", "10uF": "CL10A106KP8NNNC"}
    add(f"C{n}", mpn[value], "C0603", value, ["GND", rail])


def pull(n, net, upstream=False):
    add(f"R{n}", "0603WAF4701T5E" if upstream else "0603WAF1002T5E", "R0603",
        "4.7k" if upstream else "10k", [net, "HEAD_3V3"])


pull(30, "HEAD_SDA", True)
pull(31, "HEAD_SCL", True)
pull(32, "HEAD_RST_N")
channels = ("OLED_L", "OLED_R", "TOF_L", "TOF_C", "TOF_R")
mux = ["GND", "GND", "HEAD_RST_N"]
for i, name in enumerate(channels):
    sda, scl = name + "_SDA", name + "_SCL"
    if i == 4:
        mux.append("GND")  # PW pin 12, between channel 3 and channel 4
    mux.extend([sda, scl])
    pull(33 + 2*i, sda)
    pull(34 + 2*i, scl)
    if i < 2:
        add(f"J{12+i}", "22035045", "5267-04A", name, ["GND", "HEAD_3V3", scl, sda])
    else:
        # The carrier provides the XSHUT pull-up. No MCU push-pull on the sensor pins.
        add(f"J{12+i}", "22035065", "5267-06A", name, ["HEAD_3V3", "GND", scl, sda, "", ""])

# SD5..SC7 unused, A2 low, upstream SCL then SDA, and VCC on pin 24.
mux.extend([""]*6 + ["GND", "HEAD_SCL", "HEAD_SDA", "HEAD_3V3"])
add("U10", "TCA9548APWR", "TSSOP24", "TCA9548A", mux)
assert len(mux) == 24 and len({p["ref"] for p in parts}) == len(parts) == 29
