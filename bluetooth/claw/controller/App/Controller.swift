import Combine
import CoreBluetooth
import Foundation

private let serviceID = CBUUID(string: "AB232640-447A-481C-BA13-6009B4500002")
private let controlID = CBUUID(string: "AB232640-447A-481C-BA13-6009B4500003")
private let displayID = CBUUID(string: "AB232640-447A-481C-BA13-6009B4500004")

enum Move: UInt8 {
    case left = 1, right, drop
}

struct Panel {
    static let prizes = ["Pip", "Mochi", "Bean", "Miso", "Boba"]
    let position: Int
    let busy: Bool
    let stock: UInt8
    let result: Int
    let score: Int

    init?(_ bytes: Data) {
        guard bytes.count == 5, bytes[0] <= 8, bytes[3] <= 6 else { return nil }
        position = Int(bytes[0])
        busy = bytes[1] != 0
        stock = bytes[2]
        result = Int(bytes[3])
        score = Int(bytes[4])
    }

    var message: String {
        if busy { return "Grabbing..." }
        if result == 1 { return "So close!" }
        if result > 1 { return "Got \(Self.prizes[result - 2])!" }
        return "Line it up!"
    }
}

final class Controller: NSObject, ObservableObject, CBCentralManagerDelegate, CBPeripheralDelegate {
    @Published private(set) var status = "Searching"
    @Published private(set) var panel: Panel?
    @Published private(set) var pending: Move?
    private var central: CBCentralManager!
    private var cabinet: CBPeripheral?
    private var controls: CBCharacteristic?

    override init() {
        super.init()
        central = CBCentralManager(delegate: self, queue: nil)
    }

    func play(_ move: Move) {
        guard let cabinet, let controls, panel?.busy == false, pending == nil else { return }
        pending = move
        cabinet.writeValue(Data([move.rawValue]), for: controls, type: .withResponse)
    }

    func centralManagerDidUpdateState(_ central: CBCentralManager) {
        panel = nil
        pending = nil
        controls = nil
        cabinet = nil
        switch central.state {
        case .poweredOn:
            status = "Searching"
            central.scanForPeripherals(withServices: [serviceID])
        case .unauthorized: status = "Access denied"
        case .unsupported: status = "No Bluetooth"
        case .poweredOff: status = "Bluetooth off"
        default: status = "Starting"
        }
    }

    func centralManager(_ central: CBCentralManager, didDiscover peripheral: CBPeripheral,
                        advertisementData: [String: Any], rssi RSSI: NSNumber) {
        guard cabinet == nil else { return }
        cabinet = peripheral
        status = "Connecting"
        central.stopScan()
        central.connect(peripheral)
    }

    func centralManager(_ central: CBCentralManager, didConnect peripheral: CBPeripheral) {
        peripheral.delegate = self
        peripheral.discoverServices([serviceID])
    }

    func centralManager(_ central: CBCentralManager, didDisconnectPeripheral peripheral: CBPeripheral, error: Error?) {
        centralManagerDidUpdateState(central)
    }

    func centralManager(_ central: CBCentralManager, didFailToConnect peripheral: CBPeripheral, error: Error?) {
        status = "Cabinet busy"
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in
            guard let self, self.cabinet === peripheral else { return }
            self.centralManagerDidUpdateState(central)
        }
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverServices error: Error?) {
        guard let service = peripheral.services?.first(where: { $0.uuid == serviceID }) else {
            central.cancelPeripheralConnection(peripheral)
            return
        }
        peripheral.discoverCharacteristics([controlID, displayID], for: service)
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverCharacteristicsFor service: CBService, error: Error?) {
        controls = service.characteristics?.first { $0.uuid == controlID }
        guard controls != nil, let display = service.characteristics?.first(where: { $0.uuid == displayID }) else {
            central.cancelPeripheralConnection(peripheral)
            return
        }
        peripheral.setNotifyValue(true, for: display)
    }

    func peripheral(_ peripheral: CBPeripheral, didUpdateNotificationStateFor characteristic: CBCharacteristic, error: Error?) {
        if error != nil || !characteristic.isNotifying {
            central.cancelPeripheralConnection(peripheral)
        }
    }

    func peripheral(_ peripheral: CBPeripheral, didUpdateValueFor characteristic: CBCharacteristic, error: Error?) {
        guard error == nil, characteristic.uuid == displayID, let data = characteristic.value, let new = Panel(data) else { return }
        panel = new
        status = "Connected"
    }

    func peripheral(_ peripheral: CBPeripheral, didWriteValueFor characteristic: CBCharacteristic, error: Error?) {
        pending = nil
        if error != nil { status = "Try again" }
    }
}
