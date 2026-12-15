import SwiftUI

private let ink = Color(red: 0.16, green: 0.09, blue: 0.27)
private let pink = Color(red: 1, green: 0.42, blue: 0.60)
private let gold = Color(red: 1, green: 0.82, blue: 0.34)
private let mint = Color(red: 0.38, green: 0.94, blue: 0.82)
private let ivory = Color(red: 1, green: 0.96, blue: 0.84)

private struct ArcadeButton: ButtonStyle {
    let fill: Color
    let down: Bool

    func makeBody(configuration: Configuration) -> some View {
        let pressed = down || configuration.isPressed
        let key = RoundedRectangle(cornerRadius: 38, style: .continuous)
        return configuration.label
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .foregroundStyle(ink)
            .background(key.fill(fill.gradient))
            .overlay(key.inset(by: 5).stroke(.white.opacity(0.5), lineWidth: 3))
            .overlay(key.stroke(ink, lineWidth: 5))
            .background(key.fill(ink).offset(y: pressed ? 2 : 10))
            .offset(y: pressed ? 8 : 0)
            .contentShape(key)
    }
}

struct Console: View {
    @ObservedObject var pad: Controller
    private var display: Panel? { pad.panel }
    private var enabled: Bool { display?.busy == false }

    var body: some View {
        GeometryReader { proxy in
            let scale = min(proxy.size.width / 390, proxy.size.height / 730)
            VStack(spacing: 0) {
                HStack {
                    Circle().fill(display == nil ? pink : mint).frame(width: 11, height: 11)
                        .overlay(Circle().stroke(ink, lineWidth: 2))
                    Text(pad.status.uppercased()).tracking(1)
                    Spacer()
                    Image(systemName: "trophy.fill")
                    Text(String(format: "%02d", display?.score ?? 0)).monospacedDigit()
                }
                .font(.system(size: 16, weight: .heavy, design: .rounded))
                Spacer()
                HStack(spacing: 5) {
                    Image(systemName: "sparkle").font(.system(size: 26))
                    Text("Claw Club").font(.system(size: 54, weight: .black, design: .rounded))
                        .tracking(-2.2).rotationEffect(.degrees(-3)).shadow(color: ivory, radius: 0, y: 4)
                    Image(systemName: "sparkle").font(.system(size: 26))
                }
                Spacer()
                screen.frame(height: 228)
                Spacer()
                HStack(spacing: 19) {
                    arrow(.left, symbol: "arrow.left", label: "Left")
                    arrow(.right, symbol: "arrow.right", label: "Right")
                }
                .frame(height: 92)
                Spacer().frame(height: 30)
                Button { pad.play(.drop) } label: {
                    HStack(spacing: 16) {
                        Image(systemName: "arrow.down.circle.fill")
                        Text("DROP").tracking(2)
                    }.font(.system(size: 40, weight: .black, design: .rounded))
                }
                .buttonStyle(ArcadeButton(fill: pink, down: display?.busy == true))
                .disabled(!enabled)
                .frame(height: 105).accessibilityLabel("Drop")
                Spacer()
                HStack(spacing: 6) {
                    ForEach(0..<9) { _ in
                        Capsule().fill(ink.opacity(0.65)).frame(width: 5, height: 19).rotationEffect(.degrees(24))
                    }
                }
            }
            .foregroundStyle(ink)
            .frame(width: 332, height: 690)
            .scaleEffect(scale)
            .frame(width: proxy.size.width, height: proxy.size.height)
        }
        .background(gold.ignoresSafeArea())
        .preferredColorScheme(.light)
    }

    private func arrow(_ direction: Move, symbol: String, label: String) -> some View {
        Button { pad.play(direction) } label: {
            Image(systemName: symbol).font(.system(size: 44, weight: .black, design: .rounded))
        }
        .buttonStyle(ArcadeButton(fill: ivory, down: pad.pending == direction))
        .disabled(!enabled).accessibilityLabel(label)
    }

    private var screen: some View {
        VStack(spacing: 11) {
            HStack(spacing: 0) {
                ForEach(0..<9) { step in
                    Image(systemName: "arrowtriangle.down.fill")
                        .foregroundStyle(gold)
                        .opacity(step == display?.position ? 1 : 0)
                        .frame(width: 32, height: 23)
                }
            }.font(.system(size: 22, weight: .black))
            HStack(spacing: 0) {
                ForEach(0..<5) { slot in
                    Plush(kind: slot)
                        .frame(width: 51, height: 51)
                        .opacity(((display?.stock ?? 31) & (1 << slot)) != 0 ? 1 : 0.13)
                        .frame(width: 64)
                }
            }
            Text(display?.message ?? pad.status)
                .font(.system(size: 33, weight: .black, design: .rounded))
                .foregroundStyle(mint)
                .padding(.top, 7)
            Text(display == nil ? "CLAW CLUB OFFLINE" : "BLUETOOTH  /  CLAW CLUB")
                .font(.system(size: 13, weight: .bold, design: .monospaced))
                .tracking(1.3).foregroundStyle(ivory.opacity(0.8))
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(RoundedRectangle(cornerRadius: 32).fill(ink)
            .shadow(color: .white.opacity(0.68), radius: 0, y: 5))
        .overlay(RoundedRectangle(cornerRadius: 24).inset(by: 7).stroke(.white.opacity(0.17), lineWidth: 3))
    }
}
