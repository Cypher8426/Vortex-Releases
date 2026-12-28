// The Vortex.exe people open: unpacks the app, hides it to the tray on minimise, quits it on close.
package main

import (
	_ "embed"
	"crypto/sha256"
	"encoding/hex"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"syscall"
	"time"
	"unsafe"
)

var (
	u, s      = syscall.NewLazyDLL("user32.dll"), syscall.NewLazyDLL("shell32.dll")
	find      = u.NewProc("FindWindowW")
	iconic    = u.NewProc("IsIconic")
	alive     = u.NewProc("IsWindow")
	show      = u.NewProc("ShowWindow")
	front     = u.NewProc("SetForegroundWindow")
	register  = u.NewProc("RegisterClassExW")
	create    = u.NewProc("CreateWindowExW")
	def       = u.NewProc("DefWindowProcW")
	get       = u.NewProc("GetMessageW")
	dispatch  = u.NewProc("DispatchMessageW")
	post      = u.NewProc("PostMessageW")
	notify    = s.NewProc("Shell_NotifyIconW")
	extract   = s.NewProc("ExtractIconW")
	send      = u.NewProc("SendMessageW")
	icon      uintptr
	window    uintptr
	data      notifyData
)

//go:embed core.exe
var core []byte

// unpack writes the app once per new build, so in-app updates to it are kept.
func unpack() string {
	dir := filepath.Join(os.Getenv("LOCALAPPDATA"), "VortexApp")
	os.MkdirAll(dir, 0755)
	app, mark := filepath.Join(dir, "VortexCore.exe"), filepath.Join(dir, "core.sha")
	h := sha256.Sum256(core)
	sum := hex.EncodeToString(h[:])
	old, _ := os.ReadFile(mark)
	if _, err := os.Stat(app); err != nil || string(old) != sum {
		if os.WriteFile(app, core, 0755) == nil {
			os.WriteFile(mark, []byte(sum), 0644)
		}
	}
	return app
}

const tray = 0x8001 // our tray callback message

type notifyData struct {
	Size              uint32
	Wnd               uintptr
	ID, Flags, Msg    uint32
	Icon              uintptr
	Tip               [128]uint16
	State, StateMask  uint32
	Info              [256]uint16
	Version           uint32
	Title             [64]uint16
	InfoFlags         uint32
	GUID              [16]byte
	Balloon           uintptr
}

type class struct {
	Size, Style                         uint32
	Proc                                uintptr
	ClsExtra, WndExtra                  int32
	Inst, Icon, Cursor, Brush           uintptr
	Menu, Name                          *uint16
	Small                               uintptr
}

func w(t string) *uint16 { p, _ := syscall.UTF16PtrFromString(t); return p }
func ptr(p *uint16) uintptr { return uintptr(unsafe.Pointer(p)) }

func vortex() uintptr {
	h, _, _ := find.Call(ptr(w("Chrome_WidgetWin_1")), ptr(w("Vortex")))
	return h
}

func restore() {
	if window != 0 {
		show.Call(window, 5) // SW_SHOW
		show.Call(window, 9) // SW_RESTORE
		front.Call(window)
	}
}

func quit() {
	notify.Call(2, uintptr(unsafe.Pointer(&data)))
	c := exec.Command("taskkill", "/F", "/IM", "VortexCore.exe")
	c.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	c.Run()
	os.Exit(0)
}

func proc(h, msg, wp, lp uintptr) uintptr {
	if msg == tray {
		switch lp {
		case 0x202: // left click
			restore()
		case 0x205: // right click: quit at once
			if window != 0 {
				restore() // a hidden window can ignore close
				post.Call(window, 0x10, 0, 0)
				time.Sleep(400 * time.Millisecond)
			}
			quit()
		}
		return 0
	}
	r, _, _ := def.Call(h, msg, wp, lp)
	return r
}

func watch() {
	gone := time.Now().Add(20 * time.Second) // time allowed to start
	for ; ; time.Sleep(200 * time.Millisecond) {
		if ok, _, _ := alive.Call(window); window == 0 || ok == 0 {
			if window = vortex(); window == 0 {
				if time.Now().After(gone) {
					quit()
				}
				continue
			}
		}
		send.Call(window, 0x80, 0, icon) // WM_SETICON, so the taskbar gets the sharp icon
		send.Call(window, 0x80, 1, icon)
		gone = time.Now().Add(6 * time.Second) // lets an update restart the window
		if m, _, _ := iconic.Call(window); m != 0 {
			show.Call(window, 0) // SW_HIDE
		}
	}
}

func main() {
	runtime.LockOSThread()
	name := w("VortexTray")
	if h, _, _ := find.Call(ptr(name), 0); h != 0 { // already running: just open it
		post.Call(h, tray, 0, 0x202)
		return
	}
	me, _ := os.Executable()
	app := unpack()
	c := class{Proc: syscall.NewCallback(proc), Name: name}
	c.Size = uint32(unsafe.Sizeof(c))
	register.Call(uintptr(unsafe.Pointer(&c)))
	h, _, _ := create.Call(0, ptr(name), ptr(name), 0, 0, 0, 0, 0, 0, 0, 0, 0)
	window = vortex()
	if window == 0 {
		if exec.Command(app).Start() != nil {
			u.NewProc("MessageBoxW").Call(0, ptr(w("Vortex could not start.")), ptr(name), 0)
			return
		}
	} else {
		restore()
	}
	icon, _, _ = extract.Call(0, ptr(w(me)), 0)
	data = notifyData{Wnd: h, ID: 1, Flags: 7, Msg: tray, Icon: icon}
	data.Size = uint32(unsafe.Sizeof(data))
	tip, _ := syscall.UTF16FromString("Vortex (click to open, right-click to quit)")
	copy(data.Tip[:], tip)
	notify.Call(0, uintptr(unsafe.Pointer(&data)))
	go watch()
	var m [64]byte
	for {
		if r, _, _ := get.Call(uintptr(unsafe.Pointer(&m)), 0, 0, 0); int32(r) <= 0 {
			return
		}
		dispatch.Call(uintptr(unsafe.Pointer(&m)))
	}
}
