import SwiftUI

/// The row of tiny prize faces on the remote. Same order as the five stops in the cabinet.
struct Plush: View {
    let kind: Int

    var body: some View {
        Canvas { context, size in
            context.scaleBy(x: size.width / 60, y: size.height / 60)
            let ink = Color(red: 0.18, green: 0.11, blue: 0.27)
            let pastel = [Color(red: 1, green: 0.82, blue: 0.35), Color(red: 1, green: 0.62, blue: 0.78),
                          Color(red: 0.52, green: 0.88, blue: 0.64), Color(red: 1, green: 0.68, blue: 0.45),
                          Color(red: 0.77, green: 0.69, blue: 1)][kind]
            func oval(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ color: Color) {
                let box = CGRect(x: x - w / 2, y: y - h / 2, width: w, height: h)
                context.fill(Path(ellipseIn: box), with: .color(color))
            }
            switch kind {
            case 0:
                oval(27, 16, 9, 14, pastel)
                oval(34, 17, 8, 11, pastel)
            case 1:
                for x: CGFloat in [17, 43] {
                    oval(x, 15, 13, 30, pastel)
                    oval(x, 14, 6, 18, .pink)
                }
            case 2, 4:
                for x: CGFloat in [15, 45] {
                    oval(x, 20, 22, 23, pastel)
                    if kind == 4 { oval(x, 20, 13, 12, .purple) }
                }
            default:
                var ears = Path()
                ears.addLines([CGPoint(x: 4, y: 33), CGPoint(x: 7, y: 5), CGPoint(x: 28, y: 21),
                               CGPoint(x: 32, y: 21), CGPoint(x: 53, y: 5), CGPoint(x: 56, y: 33)])
                context.fill(ears, with: .color(pastel))
            }
            oval(30, 34, 55, 40, pastel)
            for x: CGFloat in [15, 45] {
                let y: CGFloat = kind == 2 ? 21 : 31
                oval(x, y, 6, 8, ink)
                oval(x - 1, y - 1, 2, 2, .white)
                oval(x, 39, 9, 5, .pink.opacity(0.65))
            }
            if kind == 0 {
                oval(30, 37, 19, 10, .orange)
                oval(30, 37, 14, 2, ink)
            } else {
                if kind == 4 { oval(30, 39, 21, 17, .white) }
                let span: CGFloat = kind == 2 ? 10 : 5
                var mouth = Path()
                mouth.move(to: CGPoint(x: 30 - span, y: 37))
                mouth.addQuadCurve(to: CGPoint(x: 30 + span, y: 37), control: CGPoint(x: 30, y: 45))
                context.stroke(mouth, with: .color(ink), style: StrokeStyle(lineWidth: 3, lineCap: .round))
            }
        }
        .accessibilityLabel(Panel.prizes[kind])
    }
}
