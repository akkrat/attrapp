# Claw Club

<p align="center">
  <a href="https://everlof.github.io/attrapp/claw-club.mp4"><img src="../../measurements/clips/claw-club.webp" width="640" alt="The cabinet and the controller side by side, both saying Got Bean! after the claw caught the frog"></a>
</p>
<p align="center"><sub>
  The first win, replayed from the controller's run on the Mac with sound added. <a href="https://everlof.github.io/attrapp/claw-club.mp4">Play the clip.</a>
</sub></p>

An arcade cabinet on the Mac and a SwiftUI controller. The controller scans for a Bluetooth
peripheral called **Claw Club**, connects and subscribes to its display. Each button writes one
byte. The cabinet runs the game and sends back the result. The app has no HTTP client, game engine
or knowledge of attrapp.

## Play

Run from the root of the repository with Python 3.11 or later.

```sh
python3 bluetooth/claw/cabinet.py
```

Open [the cabinet](http://127.0.0.1:5813/) on the same Mac. Use the arrow keys to line up the claw
and space to drop it, or click the buttons. The five toys occupy alternate stops on the rail.
Collect all five to refill the machine. Reloading the page keeps the game. Restarting the host resets it.

The controls on the cabinet switch off while a Bluetooth controller is connected. Quit the
controller to get them back. Both ports are local to the Mac. Use `--port` to change the Bluetooth
port and `--web` for the page.

## Connect a controller

Keep the cabinet running. Pick a fresh label for each build. Start the controller after the cabinet
and restart it if you restart the host.

### iOS Simulator

Use Xcode, XcodeGen, and an already booted lab device. Set `DEVICE` to its identifier. The first
two commands build for the Simulator without booting one. The library goes into the app at launch.

```sh
python3 experiments/bluetooth_device.py build arcade-1
python3 experiments/xctest_device.py build arcade-ios-1 bluetooth/claw/controller
xcrun simctl install "$DEVICE" build/arcade-ios-1/DerivedData/Build/Products/Debug-iphonesimulator/ClawClub.app
SIMCTL_CHILD_DYLD_INSERT_LIBRARIES="$PWD/build/bluetooth-arcade-1/attrapp-bluetooth.dylib" \
SIMCTL_CHILD_ATTRAPP_BLUETOOTH=127.0.0.1:5812 \
  xcrun simctl launch "$DEVICE" dev.scratch.simulacrum.clawclub
```

### Mac

The same controller also builds for macOS. This links the Bluetooth stand-in right into the
executable, as the library tests do. No Simulator is needed.

```sh
mkdir -p build && mkdir build/arcade-mac-1
xcrun --sdk macosx clang -fobjc-arc -c bluetooth/attrapp-bluetooth.m -o build/arcade-mac-1/radio.o
xcrun --sdk macosx swiftc -parse-as-library bluetooth/claw/controller/App/*.swift \
  build/arcade-mac-1/radio.o -framework CoreBluetooth -o build/arcade-mac-1/ClawClub
ATTRAPP_BLUETOOTH=127.0.0.1:5812 build/arcade-mac-1/ClawClub
```

## What goes over Bluetooth

The host reuses [the example peripheral server](../peripherals.py) for discovery, connections and
subscriptions. It speaks [attrapp's protocol](../PROTOCOL.md) over loopback. No radio is involved.

| Characteristic | Value |
| --- | --- |
| Control, write with response | 1 left, 2 right, 3 drop. A busy claw rejects another command. |
| Display, read and notify | Five bytes. Rail position (0–8), busy flag, available toys (bits 0–4), result, score (up to 255). |

Result 0 means no result yet, 1 means a miss. Results 2–6 are Pip, Mochi, Bean, Miso and Boba.
A second controller cannot take over an occupied machine. The browser only draws what the host
reports, so the claw finishes its turn even if the page closes.

Run the game and Bluetooth exchange tests with
`python3 -m unittest discover -s scripts -p 'test_claw.py'`.
