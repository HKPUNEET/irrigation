import serial
import time

try:
    ser = serial.Serial("COM7", 9600, timeout=1.5)
    print("Port opened successfully on COM7 @ 9600 baud")

    while True:
        line = ser.readline()

        if line:  # only print when there's something
            print("Raw bytes:", repr(line))
            try:
                text = line.decode('utf-8', errors='replace').rstrip()
                print("As text :", text)
            except:
                print("Decode failed!")

        # time.sleep(0.05)                 # optional - small delay helps cpu

except Exception as e:
    print("Error:", e)