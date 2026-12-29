#!/usr/bin/env python3
"""Cliente gráfico SSH/Telnet para DXSpider.
Uso: dxclient.py [fichero.conf] [host [puerto [usuario]]]"""
import argparse
import codecs
import configparser
import os
import queue
import re
import socket
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

import paramiko

BASE = Path(__file__).resolve().parent
HOSTS = Path.home() / ".dxclient_known_hosts"
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
MAX_LINEAS = 500
MAX_HISTORIAL = 50
ORDEN_INICIAL = "set/page 0"
PROMPT = re.compile(r"\bde \S+ +\d{1,2}-\w{3}-\d{4} +\d{4}Z[^\n]*>")
DEFECTO = {"type": "ssh", "host": "", "puerto": "22", "usuario": "", "password": "",
           "codificacion": "utf-8", "pty": "yes", "eco_local": "no", "tam_fuente": "11","autoconectar": "no"}
# Si cambian estos datos hay que volver a conectar
DE_CONEXION = ("type", "host", "puerto", "usuario", "password", "codificacion", "pty")


def leer_conf(ruta):
    conf = configparser.ConfigParser(interpolation=None)
    with open(ruta, encoding="utf-8") as f:
        conf.read_file(f)
    if not conf.has_section("cluster"):
        raise ValueError("falta la sección [cluster]")
    return {**DEFECTO, **dict(conf["cluster"])}


def validar(cfg):
    cfg["type"] = cfg["type"].strip().lower()
    if cfg["type"] not in ("ssh", "telnet"):
        raise ValueError("type debe ser 'ssh' o 'telnet'")
    for clave in ("host", "usuario"):
        if not cfg[clave].strip():
            raise ValueError(f"falta '{clave}'")
    if not 0 < int(cfg["puerto"]) < 65536:
        raise ValueError("puerto no válido")
    if int(cfg["tam_fuente"]) < 6:
        raise ValueError("tam_fuente debe ser 6 o más")
    codecs.lookup(cfg["codificacion"])


def si(valor):
    return str(valor).strip().lower() in ("1", "yes", "true", "on", "si", "sí")


class Sesion:
    def __init__(self, cfg):
        self.cfg = dict(cfg)
        self.recurso = self.canal = None
        self.cancelada = False

    def cerrar(self):
        self.cancelada = True
        if self.recurso:
            self.recurso.close()


class Confirmar(paramiko.MissingHostKeyPolicy):
    """Pide confirmación la primera vez que se ve la clave de un servidor."""

    def __init__(self, cola, ses):
        self.cola, self.ses = cola, ses

    def missing_host_key(self, client, hostname, key):
        resp, listo = [], threading.Event()
        huella = ":".join(f"{b:02x}" for b in key.get_fingerprint())
        self.cola.put((self.ses, "clave", (hostname, key.get_name(), huella, resp, listo)))
        listo.wait()
        if not resp or not resp[0]:
            raise paramiko.SSHException("Clave del servidor rechazada")
        client.get_host_keys().add(hostname, key.get_name(), key)
        client.save_host_keys(str(HOSTS))


class Telnet:
    """Telnet mínimo: rechaza todas las opciones que proponga el servidor."""
    IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240

    def __init__(self, host, puerto):
        self.sock = socket.create_connection((host, puerto), timeout=15)
        self.sock.settimeout(None)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        self.cerrojo = threading.Lock()
        self.closed = False
        self.estado, self.orden = "dato", 0

    def filtrar(self, datos):
        limpio = bytearray()
        for b in datos:
            if self.estado == "dato":
                if b == self.IAC:
                    self.estado = "iac"
                elif b:
                    limpio.append(b)
            elif self.estado == "iac":
                if b in (self.DO, self.DONT, self.WILL, self.WONT):
                    self.orden, self.estado = b, "opcion"
                elif b == self.SB:
                    self.estado = "sb"
                else:
                    if b == self.IAC:
                        limpio.append(b)
                    self.estado = "dato"
            elif self.estado == "opcion":
                if self.orden in (self.DO, self.WILL):
                    no = self.WONT if self.orden == self.DO else self.DONT
                    self._enviar(bytes((self.IAC, no, b)))
                self.estado = "dato"
            elif self.estado == "sb":
                if b == self.IAC:
                    self.estado = "sb_iac"
            else:  # sb_iac
                self.estado = "dato" if b == self.SE else "sb"
        return bytes(limpio)

    def recv(self, n):
        while True:
            datos = self.sock.recv(n)
            if not datos:
                return b""
            limpio = self.filtrar(datos)
            if limpio:
                return limpio

    def _enviar(self, datos):
        with self.cerrojo:
            self.sock.sendall(datos)

    def sendall(self, datos):
        self._enviar(datos.replace(b"\xff", b"\xff\xff").replace(b"\n", b"\r\n"))

    def close(self):
        self.closed = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


class Cliente:
    def __init__(self, root, cfg, fichero):
        self.root, self.cfg, self.fichero = root, cfg, fichero
        self.cola = queue.Queue()
        self.ses = None
        self.historial, self.pos = [], 0

        # root.geometry("1200x800")
        root.rowconfigure(1, weight=1)
        root.columnconfigure(0, weight=1)

        barra = tk.Frame(root, bd=1, relief="raised")
        barra.grid(row=0, column=0, sticky="ew")
        botones = {}
        for texto, accion in (("Open", self.abrir), ("Connect", self.conectar),
                              ("Discon", self.desconectar), ("Settings", self.ajustes)):
            botones[texto] = tk.Button(barra, text=texto, command=accion)
            botones[texto].pack(side="left", padx=2, pady=2)
        tk.Button(barra, text="Exit", command=self.cerrar).pack(side="right", padx=2, pady=2)
        tk.Button(barra, text="Clear", command=self.limpiar).pack(side="right", padx=2, pady=2)
        self.b_con, self.b_des = botones["Connect"], botones["Discon"]

        # self.salida = ScrolledText(root, wrap="char", state="disabled", bg="white", fg="black")
        self.salida = ScrolledText(root, width=132, height=40, wrap="char", state="disabled", bg="white", fg="black")
        self.salida.grid(row=1, column=0, sticky="nsew")
        self.estado = tk.Label(root, anchor="w")
        self.estado.grid(row=2, column=0, sticky="ew")
        self.entrada = tk.Entry(root, bg="white", fg="black", insertbackground="black")
        self.entrada.grid(row=3, column=0, sticky="ew")

        self.entrada.bind("<Return>", self.enviar)
        self.entrada.bind("<KP_Enter>", self.enviar)
        self.entrada.bind("<Up>", lambda e: self.navegar(-1))
        self.entrada.bind("<Down>", lambda e: self.navegar(1))
        root.bind("<F5>", lambda e: self.conectar())
        root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.entrada.focus_set()
        self.aplicar_aspecto()
        self.ver_estado("Desconectado")
        self.procesar()

    # --- interfaz
    def aplicar_aspecto(self):
        fuente = ("DejaVu Sans Mono", int(self.cfg["tam_fuente"]))
        self.salida.config(font=fuente)
        self.entrada.config(font=fuente)
        nombre = self.fichero.name if self.fichero else "sin fichero"
        self.root.title(f"DXClient - {nombre}")

    def ver_estado(self, texto):
        c = self.cfg
        self.estado.config(
            text=f"{texto}  |  {c['type'].upper()}  Nodo: {c['host']}  Puerto: {c['puerto']}")
        self.b_con.config(state="disabled" if self.ses else "normal")
        self.b_des.config(state="normal" if self.ses else "disabled")

    def avisar(self, texto):
        self.ver_estado(texto)
        self.mostrar(f"\n*** {texto}\n")

    def mostrar(self, texto):
        texto = ANSI.sub("", texto).replace("\r", "").replace("\a", "")
        abajo = self.salida.yview()[1] >= 0.999
        self.salida.config(state="normal")
        self.salida.insert("end", texto)
        sobran = int(self.salida.index("end-1c").split(".")[0]) - MAX_LINEAS
        if sobran > 0:
            self.salida.delete("1.0", f"{sobran + 1}.0")
        self.salida.config(state="disabled")
        if abajo:
            self.salida.see("end")

    def pedir_password(self, cfg):
        return simpledialog.askstring(
            "Contraseña", f"{cfg['usuario']}@{cfg['host']}:", show="*", parent=self.root)
    def limpiar(self):
        self.salida.config(state="normal")
        self.salida.delete("1.0", "end")
        self.salida.config(state="disabled")
        
    # --- botones
    def conectar(self):
        if self.ses:
            return
        try:
            validar(self.cfg)
        except (ValueError, LookupError) as e:
            messagebox.showerror("Configuración", str(e), parent=self.root)
            return
        ses = Sesion(self.cfg)
        if ses.cfg["type"] == "ssh" and not ses.cfg["password"]:
            ses.cfg["password"] = self.pedir_password(ses.cfg) or ""
            if not ses.cfg["password"]:
                return
        self.salida.see("end")
        self.ses = ses
        self.ver_estado("Conectando...")
        threading.Thread(target=self.hilo, args=(ses,), daemon=True).start()

    def desconectar(self):
        if self.ses:
            ses, self.ses = self.ses, None
            ses.cerrar()
            self.avisar("Desconectado")

    def abrir(self):
        ruta = filedialog.askopenfilename(
            parent=self.root, initialdir=os.getcwd(),
            filetypes=[("Configuración", "*.conf")])
        if not ruta:
            return
        try:
            nueva = leer_conf(ruta)
            validar(nueva)
        except (OSError, configparser.Error, ValueError, LookupError) as e:
            messagebox.showerror("Configuración", f"{ruta}: {e}", parent=self.root)
            return
        self.desconectar()
        self.cfg, self.fichero = nueva, Path(ruta)
        self.aplicar_aspecto()
        self.avisar(f"Cargado {self.fichero.name}")

    def ajustes(self):
        v = tk.Toplevel(self.root)
        v.title("Settings")
        v.transient(self.root)
        v.resizable(False, False)
        campos = {}
        for fila, clave in enumerate(DEFECTO):
            tk.Label(v, text=clave).grid(row=fila, column=0, sticky="w", padx=6, pady=2)
            var = tk.StringVar(v, value=self.cfg[clave])
            if clave == "type":
                w = ttk.Combobox(v, textvariable=var, values=("ssh", "telnet"), state="readonly")
            elif clave in ("pty", "eco_local", "autoconectar"):
                var.set("yes" if si(self.cfg[clave]) else "no")
                w = tk.Checkbutton(v, variable=var, onvalue="yes", offvalue="no")
            else:
                w = tk.Entry(v, textvariable=var, width=30,
                             show="*" if clave == "password" else "")
            w.grid(row=fila, column=1, sticky="w", padx=6, pady=2)
            campos[clave] = var

        def recoger():
            nueva = {**self.cfg, **{k: var.get().strip() for k, var in campos.items()}}
            nueva["password"] = campos["password"].get()
            try:
                validar(nueva)
            except (ValueError, LookupError) as e:
                messagebox.showerror("Settings", str(e), parent=v)
                return None
            return nueva

        def usar(nueva):
            if any(nueva[k] != self.cfg[k] for k in DE_CONEXION):
                self.desconectar()
            self.cfg = nueva
            v.destroy()
            self.aplicar_aspecto()
            self.ver_estado("Conectado" if self.ses and self.ses.canal else "Desconectado")

        def aplicar():
            nueva = recoger()
            if nueva:
                usar(nueva)

        def salvar():
            nueva = recoger()
            if not nueva:
                return
            ruta = filedialog.asksaveasfilename(
                parent=v, initialdir=os.getcwd(), defaultextension=".conf",
                initialfile=self.fichero.name if self.fichero else "default.conf",
                filetypes=[("Configuración", "*.conf")])
            if not ruta:
                return
            conf = configparser.ConfigParser(interpolation=None)
            conf["cluster"] = nueva
            try:
                # contiene la contraseña: solo legible por su dueño
                fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    os.fchmod(f.fileno(), 0o600)
                    conf.write(f)
            except OSError as e:
                messagebox.showerror("Salvar", str(e), parent=v)
                return
            self.fichero = Path(ruta)
            usar(nueva)

        pie = tk.Frame(v)
        pie.grid(row=len(DEFECTO), column=0, columnspan=2, pady=6)
        for texto, accion in (("Cancelar", v.destroy), ("Aplicar", aplicar), ("Salvar", salvar)):
            tk.Button(pie, text=texto, command=accion).pack(side="left", padx=4)
        v.wait_visibility()
        v.grab_set()

    def cerrar(self):
        if self.ses:
            self.ses.cerrar()
            self.ses = None
        self.root.destroy()

    # --- conexión (hilo aparte)
    def abrir_ssh(self, ses):
        c = ses.cfg
        ssh = ses.recurso = paramiko.SSHClient()
        if HOSTS.exists():
            ssh.load_host_keys(str(HOSTS))
        ssh.set_missing_host_key_policy(Confirmar(self.cola, ses))
        ssh.connect(c["host"], port=int(c["puerto"]), username=c["usuario"],
                    password=c["password"], look_for_keys=False,
                    allow_agent=False, timeout=15)
        ssh.get_transport().set_keepalive(60)
        canal = ssh.get_transport().open_session()
        if si(c["pty"]):
            canal.get_pty(term="dumb", width=200, height=50)
        canal.invoke_shell()
        canal.set_combine_stderr(True)
        return canal

    def hilo(self, ses):
        c = ses.cfg
        final = "Desconectado"
        try:
            telnet = c["type"] == "telnet"
            if telnet:
                canal = ses.recurso = Telnet(c["host"], int(c["puerto"]))
            else:
                canal = self.abrir_ssh(ses)
            if ses.cancelada:
                return
            ses.canal = canal
            self.cola.put((ses, "estado", "Conectado"))
            cod = c["codificacion"]
            deco = codecs.getincrementaldecoder(cod)(errors="replace")
            pendientes = ["login", "password"] if telnet else []
            previo = ""
            iniciar, reciente = True, ""
            while not ses.cancelada:
                datos = canal.recv(4096)
                if not datos:
                    break
                texto = deco.decode(datos)
                self.cola.put((ses, "texto", texto))
                if iniciar:
                    reciente = (reciente + ANSI.sub("", texto))[-500:]
                    if PROMPT.search(reciente):
                        iniciar = False
                        pendientes = []
                        canal.sendall((ORDEN_INICIAL + "\n").encode(cod, "replace"))
                if pendientes:
                    previo = (previo + texto)[-200:].lower().rstrip()
                    if "login" in pendientes and previo.endswith(("login:", "call:", "callsign:")):
                        pendientes.remove("login")
                        canal.sendall((c["usuario"] + "\n").encode(cod, "replace"))
                    elif previo.endswith("password:"):
                        pendientes = []
                        clave = c["password"] or self.pedir_clave(ses)
                        if clave:
                            canal.sendall((clave + "\n").encode(cod, "replace"))
        except Exception as e:
            final = f"Error: {e}"
        finally:
            if ses.recurso:
                ses.recurso.close()
            self.cola.put((ses, "fin", final))

    def pedir_clave(self, ses):
        resp, listo = [], threading.Event()
        self.cola.put((ses, "password", (resp, listo)))
        listo.wait()
        return resp[0] if resp else None

    def procesar(self):
        while not self.cola.empty():
            ses, tipo, dato = self.cola.get()
            if ses is not self.ses:  # restos de una conexión ya cerrada
                if tipo in ("password", "clave"):
                    dato[-1].set()
                continue
            if tipo == "texto":
                self.mostrar(dato)
            elif tipo == "estado":
                self.avisar(dato)
            elif tipo == "fin":
                self.ses = None
                self.avisar(dato)
            elif tipo == "password":
                resp, listo = dato
                resp.append(self.pedir_password(ses.cfg))
                listo.set()
            elif tipo == "clave":
                host, alg, huella, resp, listo = dato
                resp.append(messagebox.askyesno(
                    "Clave nueva del servidor",
                    f"{host}\n{alg}\nMD5 {huella}\n\n¿Aceptar y guardar?"))
                listo.set()
        self.root.after(100, self.procesar)

    def enviar(self, _evento):
        orden = self.entrada.get().strip()
        ses = self.ses
        if not ses or not ses.canal:
            self.ver_estado("Sin conexión")
            return "break"
        try:
            ses.canal.sendall((orden + "\n").encode(ses.cfg["codificacion"], "replace"))
        except OSError as e:
            self.ver_estado(f"Error al enviar: {e}")
            return "break"
        if orden:
            self.historial.append(orden)
            del self.historial[:-MAX_HISTORIAL]
            if si(self.cfg["eco_local"]):
                self.mostrar(f"> {orden}\n")
        self.pos = len(self.historial)
        self.entrada.delete(0, "end")
        return "break"

    def navegar(self, paso):
        if self.historial:
            self.pos = max(0, min(len(self.historial), self.pos + paso))
            self.entrada.delete(0, "end")
            if self.pos < len(self.historial):
                self.entrada.insert(0, self.historial[self.pos])
        return "break"


def main():
    ap = argparse.ArgumentParser(description="Cliente SSH/Telnet para DXSpider")
    ap.add_argument("host", nargs="?")
    ap.add_argument("port", nargs="?", type=int)
    ap.add_argument("user", nargs="?")
    argv = sys.argv[1:]
    fichero = Path(argv.pop(0)) if argv and argv[0].endswith(".conf") else None
    args = ap.parse_args(argv)
    explicito = fichero is not None
    fichero = fichero or Path("default.conf")
    if not fichero.exists():
        fichero = BASE / fichero

    root = tk.Tk()
    cfg = dict(DEFECTO)
    try:
        if fichero.exists():
            cfg = leer_conf(fichero)
        elif explicito:
            raise ValueError("no existe")
        else:
            fichero = None
    except (OSError, configparser.Error, ValueError) as e:
        messagebox.showerror("Configuración", f"{fichero}: {e}")
        fichero = None
    previo = (cfg["host"], cfg["usuario"])
    for clave, valor in (("host", args.host), ("puerto", args.port), ("usuario", args.user)):
        if valor is not None:
            cfg[clave] = str(valor)
    if (cfg["host"], cfg["usuario"]) != previo:
        cfg["password"] = ""
    try:
        int(cfg["tam_fuente"])
    except ValueError:
        cfg["tam_fuente"] = DEFECTO["tam_fuente"]

    app = Cliente(root, cfg, fichero)
    # if cfg["host"] and cfg["usuario"]:
    if si(cfg["autoconectar"]) and cfg["host"] and cfg["usuario"]:
        root.after(200, app.conectar)
    root.mainloop()

if __name__ == "__main__":
    main()
