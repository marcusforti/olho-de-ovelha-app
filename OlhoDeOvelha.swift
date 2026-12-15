// Olho de Ovelha: a tela do Mac fica sempre acesa, mas só o dono mexe.
// Se a webcam passa ESPERA segundos sem ver o rosto dele, uma capa da Sheep
// cobre todas as telas e prende teclado e mouse. Quando ele volta, a capa some.
// Uso: "Olho de Ovelha.app" (vigia)  |  "Olho de Ovelha.app" --args --cadastrar (grava o rosto)
import AppKit
import AVFoundation
import CryptoKit

let ESPERA: TimeInterval = 10
let INTERVALO: TimeInterval = 1.0  // um quadro por segundo basta para a espera de 10 s
let CASA = NSHomeDirectory() + "/.olho-de-ovelha"
// cerebro.py, modelos/ e animacoes/ vão dentro do app (Contents/Resources)
let PASTA = Bundle.main.resourcePath!
let PYTHON = NSHomeDirectory() + "/.venvs/olho-de-ovelha/bin/python"
// nome na capa: ~/.olho-de-ovelha/nome ou o primeiro nome do usuário do Mac
let NOME: String = {
    if let n = try? String(contentsOfFile: NSHomeDirectory() + "/.olho-de-ovelha/nome", encoding: .utf8)
        .trimmingCharacters(in: .whitespacesAndNewlines), !n.isEmpty { return n }
    return NSFullUserName().split(separator: " ").first.map(String.init) ?? "dono"
}()
// começa sempre pela Seda; escuro = texto claro
let ANIMACOES: [(arquivo: String, escuro: Bool)] = [
    ("04-seda.mp4", true), ("01-fio.mp4", false), ("02-orbita.mp4", true), ("03-rebanho.mp4", false)]

func registrar(_ s: String) {
    let linha = "\(ISO8601DateFormatter().string(from: Date())) \(s)\n"
    let url = URL(fileURLWithPath: CASA + "/registro.log")
    if let h = try? FileHandle(forWritingTo: url) { h.seekToEndOfFile(); h.write(linha.data(using: .utf8)!); h.closeFile() }
    else { try? linha.write(to: url, atomically: true, encoding: .utf8) }
}

// ---------- cérebro em Python (reconhecimento) ----------
final class Cerebro {
    let processo = Process()
    let entrada = Pipe(), saida = Pipe()
    var resto = ""
    var aoResponder: ((String) -> Void)?

    init(cadastrar: Bool) {
        processo.executableURL = URL(fileURLWithPath: PYTHON)
        processo.arguments = ["-I", PASTA + "/cerebro.py"] + (cadastrar ? ["cadastrar"] : [])
        processo.standardInput = entrada
        processo.standardOutput = saida
        saida.fileHandleForReading.readabilityHandler = { [weak self] h in
            guard let self, let t = String(data: h.availableData, encoding: .utf8), !t.isEmpty else { return }
            self.resto += t
            while let i = self.resto.firstIndex(of: "\n") {
                let linha = String(self.resto[..<i]); self.resto.removeSubrange(...i)
                DispatchQueue.main.async { self.aoResponder?(linha) }
            }
        }
        try? processo.run()
    }

    func enviar(_ jpeg: Data) {
        guard processo.isRunning else { return }
        var n = UInt32(jpeg.count).bigEndian
        let cabeca = Data(bytes: &n, count: 4)
        try? entrada.fileHandleForWriting.write(contentsOf: cabeca + jpeg)
    }
}

// ---------- câmera ----------
final class Camera: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    let sessao = AVCaptureSession()
    var ultimo = Date.distantPast
    var ocupado = false
    var aoQuadro: ((Data) -> Void)?
    var ultimoQuadro = Date.distantPast

    func ligar() {
        // resolução baixa e poucos quadros: gasta menos RAM e CPU
        sessao.sessionPreset = sessao.canSetSessionPreset(.cif352x288) ? .cif352x288 : .vga640x480
        guard let disp = AVCaptureDevice.default(for: .video),
              let ent = try? AVCaptureDeviceInput(device: disp), sessao.canAddInput(ent) else {
            registrar("camera: nenhuma webcam"); return
        }
        sessao.addInput(ent)
        let out = AVCaptureVideoDataOutput()
        out.alwaysDiscardsLateVideoFrames = true
        out.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]
        out.setSampleBufferDelegate(self, queue: DispatchQueue(label: "camera"))
        sessao.addOutput(out)
        sessao.startRunning()
        registrar("camera: \(disp.localizedName)")
    }

    func captureOutput(_ o: AVCaptureOutput, didOutput sb: CMSampleBuffer, from c: AVCaptureConnection) {
        ultimoQuadro = Date()
        guard !ocupado, Date().timeIntervalSince(ultimo) >= INTERVALO,
              let px = CMSampleBufferGetImageBuffer(sb) else { return }
        ultimo = Date()
        // imagem crua (BGRA), sem JPEG nem placa de vídeo: economiza RAM
        CVPixelBufferLockBaseAddress(px, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(px, .readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(px) else { return }
        var w = UInt32(CVPixelBufferGetWidth(px)).bigEndian
        var h = UInt32(CVPixelBufferGetHeight(px)).bigEndian
        let linha = CVPixelBufferGetBytesPerRow(px)
        var l = UInt32(linha).bigEndian
        var quadro = Data(bytes: &w, count: 4) + Data(bytes: &h, count: 4) + Data(bytes: &l, count: 4)
        quadro.append(Data(bytes: base, count: linha * CVPixelBufferGetHeight(px)))
        ocupado = true
        aoQuadro?(quadro)
    }
}

// ---------- capa ----------
// janela sem borda só recebe teclado (PIN) se disser que pode
final class JanelaCapa: NSWindow {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { true }
}

final class Capa {
    var janelas: [NSWindow] = []
    var campo: NSSecureTextField?
    var aoPin: ((String) -> Void)?
    var visivel: Bool { !janelas.isEmpty }
    var players: [AVPlayer] = []
    var textos: [(titulo: NSTextField, sub: NSTextField)] = []
    var indice = 0
    var observador: NSObjectProtocol?

    func tocar(_ i: Int) {
        indice = i % ANIMACOES.count
        let a = ANIMACOES[indice]
        let url = URL(fileURLWithPath: PASTA + "/animacoes/" + a.arquivo)
        for p in players { p.replaceCurrentItem(with: AVPlayerItem(url: url)); p.play() }
        let titulo = a.escuro ? NSColor(red: 0xF9/255, green: 0xF8/255, blue: 0xF7/255, alpha: 1) : NSColor(white: 0.12, alpha: 1)
        let sub = a.escuro ? NSColor(red: 0xC5/255, green: 0xC3/255, blue: 0xCB/255, alpha: 1) : NSColor(white: 0.35, alpha: 1)
        for t in textos { t.titulo.textColor = titulo; t.sub.textColor = sub }
        if let p = players.first {
            if let observador { NotificationCenter.default.removeObserver(observador) }
            observador = NotificationCenter.default.addObserver(
                forName: .AVPlayerItemDidPlayToEndTime, object: p.currentItem, queue: .main) { [weak self] _ in
                guard let self, self.visivel else { return }
                self.tocar(self.indice + 1)
            }
        }
    }

    func mostrar() {
        guard janelas.isEmpty else { return }
        for (i, tela) in NSScreen.screens.enumerated() {
            let j = JanelaCapa(contentRect: tela.frame, styleMask: .borderless, backing: .buffered, defer: false)
            j.level = NSWindow.Level(rawValue: Int(CGShieldingWindowLevel()))
            j.collectionBehavior = [.canJoinAllSpaces, .stationary, .fullScreenAuxiliary]
            j.backgroundColor = NSColor(red: 0.98, green: 0.96, blue: 0.91, alpha: 1)
            j.isOpaque = true
            j.contentView = montar(tamanho: tela.frame.size, principal: i == 0)
            j.setFrame(tela.frame, display: true)
            j.makeKeyAndOrderFront(nil)
            janelas.append(j)
        }
        tocar(0)
        prender()
        registrar("capa: ligada")
    }

    func prender() {
        NSApp.presentationOptions = [.hideDock, .hideMenuBar, .disableProcessSwitching,
                                     .disableForceQuit, .disableSessionTermination, .disableHideApplication]
        NSApp.activate(ignoringOtherApps: true)
        janelas.first?.makeKeyAndOrderFront(nil)
        if let campo { janelas.first?.makeFirstResponder(campo) }
    }

    func esconder() {
        guard !janelas.isEmpty else { return }
        janelas.forEach { $0.orderOut(nil) }
        janelas = []; campo = nil
        players.forEach { $0.pause(); $0.replaceCurrentItem(with: nil) }
        players = []; textos = []
        if let observador { NotificationCenter.default.removeObserver(observador); self.observador = nil }
        NSApp.presentationOptions = []
        NSApp.hide(nil)
        registrar("capa: desligada")
    }

    private func montar(tamanho: NSSize, principal: Bool) -> NSView {
        let v = NSView(frame: NSRect(origin: .zero, size: tamanho))
        let meio = tamanho.width / 2, h = tamanho.height
        let fundo = NSView(frame: v.bounds)
        fundo.wantsLayer = true
        let player = AVPlayer()
        player.isMuted = true
        player.preventsDisplaySleepDuringVideoPlayback = true
        let camada = AVPlayerLayer(player: player)
        camada.frame = fundo.bounds
        camada.videoGravity = .resizeAspectFill
        fundo.layer?.addSublayer(camada)
        v.addSubview(fundo)
        players.append(player)
        // texto no quarto de baixo, que as animações deixam livre
        let titulo = NSTextField(labelWithString: "Olha pra câmera, \(NOME)!")
        titulo.font = .systemFont(ofSize: 40, weight: .bold)
        titulo.alignment = .center
        titulo.frame = NSRect(x: 0, y: h * 0.14, width: tamanho.width, height: 50)
        v.addSubview(titulo)
        let sub = NSTextField(labelWithString: "A tela abre sozinha. O “bééé” é opcional.")
        sub.font = .systemFont(ofSize: 18)
        sub.alignment = .center
        sub.frame = NSRect(x: 0, y: h * 0.14 - 40, width: tamanho.width, height: 28)
        v.addSubview(sub)
        textos.append((titulo, sub))
        if principal {
            let c = NSSecureTextField(frame: NSRect(x: meio - 90, y: 60, width: 180, height: 28))
            c.placeholderString = "PIN de emergência"
            c.alignment = .center
            c.target = self; c.action = #selector(enviouPin(_:))
            v.addSubview(c); campo = c
        }
        return v
    }

    @objc func enviouPin(_ c: NSSecureTextField) { aoPin?(c.stringValue); c.stringValue = "" }
}

// ---------- app ----------
final class App: NSObject, NSApplicationDelegate {
    let cadastrando = CommandLine.arguments.contains("--cadastrar")
    var cerebro: Cerebro!
    let camera = Camera()
    let capa = Capa()
    var vistoEm = Date()   // começa com folga de ESPERA segundos
    var atividade: NSObjectProtocol?
    var janelaCadastro: NSWindow?
    var textoCadastro: NSTextField?

    func applicationDidFinishLaunching(_ n: Notification) {
        try? FileManager.default.createDirectory(atPath: CASA, withIntermediateDirectories: true)
        // tela nunca apaga nem o Mac dorme enquanto o Olho de Ovelha roda
        atividade = ProcessInfo.processInfo.beginActivity(
            options: [.idleDisplaySleepDisabled, .idleSystemSleepDisabled], reason: "Olho de Ovelha")
        cerebro = Cerebro(cadastrar: cadastrando)
        cerebro.aoResponder = { [weak self] l in self?.resposta(l) }
        camera.aoQuadro = { [weak self] d in self?.cerebro.enviar(d) }
        capa.aoPin = { [weak self] p in self?.conferirPin(p) }
        AVCaptureDevice.requestAccess(for: .video) { ok in
            DispatchQueue.main.async {
                registrar("permissao camera: \(ok)")
                if ok { self.camera.ligar() }
            }
        }
        if cadastrando { abrirCadastro() }
        else { Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in self?.tique() } }
    }

    func resposta(_ l: String) {
        camera.ocupado = false
        if cadastrando {
            textoCadastro?.stringValue = l.hasPrefix("OK") ? "Gravando seu rosto… \(l.dropFirst(3))"
                : l == "PRONTO" ? "Pronto! Rosto gravado. Pode fechar."
                : "Fique sozinho na frente da câmera, olhando para ela."
            if l == "PRONTO" { registrar("cadastro: pronto"); DispatchQueue.main.asyncAfter(deadline: .now() + 2) { NSApp.terminate(nil) } }
            return
        }
        if l.hasPrefix("EU") { vistoEm = Date() }
        if l == "SEMCADASTRO" { registrar("sem cadastro: rode com --cadastrar") }
    }

    func pausadoAte() -> Date? {
        guard let t = try? String(contentsOfFile: CASA + "/pausa", encoding: .utf8),
              let s = TimeInterval(t.trimmingCharacters(in: .whitespacesAndNewlines)) else { return nil }
        let d = Date(timeIntervalSince1970: s)
        return d > Date() ? d : nil
    }

    func tique() {
        // se o cérebro morreu, reinicia
        if !cerebro.processo.isRunning {
            registrar("cerebro caiu: reiniciando")
            cerebro = Cerebro(cadastrar: false)
            cerebro.aoResponder = { [weak self] l in self?.resposta(l) }
            camera.ocupado = false
        }
        let longe = Date().timeIntervalSince(vistoEm) > ESPERA
        if pausadoAte() != nil || !longe { capa.esconder() }
        else if !capa.visivel { capa.mostrar() }
        else if !NSApp.isActive { capa.prender() }
    }

    func conferirPin(_ p: String) {
        guard let certo = try? String(contentsOfFile: CASA + "/pin.sha256", encoding: .utf8) else { return }
        let h = SHA256.hash(data: Data(p.utf8)).map { String(format: "%02x", $0) }.joined()
        if h == certo.trimmingCharacters(in: .whitespacesAndNewlines) {
            let ate = Date().addingTimeInterval(30 * 60).timeIntervalSince1970
            try? String(Int(ate)).write(toFile: CASA + "/pausa", atomically: true, encoding: .utf8)
            registrar("pin certo: pausa de 30 min")
            capa.esconder()
        } else {
            registrar("pin errado")
        }
    }

    func abrirCadastro() {
        NSApp.setActivationPolicy(.regular)
        let j = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 520, height: 120),
                         styleMask: [.titled, .closable], backing: .buffered, defer: false)
        j.title = "Olho de Ovelha: cadastro do rosto"
        let t = NSTextField(labelWithString: "Olhe para a câmera, sozinho, por uns 20 segundos.")
        t.frame = NSRect(x: 20, y: 45, width: 480, height: 30); t.font = .systemFont(ofSize: 16)
        j.contentView?.addSubview(t)
        j.center(); j.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        janelaCadastro = j; textoCadastro = t
    }
}

// sem efeitos de câmera do macOS (reações, enquadramento): eles carregam ~100 MB
AVCaptureDevice.centerStageControlMode = .app
AVCaptureDevice.isCenterStageEnabled = false
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let delegado = App()
app.delegate = delegado
app.run()
