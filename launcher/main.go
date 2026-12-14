// Windows x64 launcher for the embedded offline application.
package main

import (
	"archive/zip"
	"bytes"
	_ "embed"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"unsafe"
)

//go:embed payload.zip
var payload []byte

func unpack(root string) error {
	archive, err := zip.NewReader(bytes.NewReader(payload), int64(len(payload)))
	if err != nil {
		return err
	}
	for _, entry := range archive.File {
		name, err := filepath.Localize(entry.Name)
		if err != nil || !entry.Mode().IsRegular() {
			return fmt.Errorf("invalid bundled file: %q", entry.Name)
		}
		path := filepath.Join(root, name)
		if err = os.MkdirAll(filepath.Dir(path), 0700); err != nil {
			return err
		}
		if err = extract(entry, path); err != nil {
			return err
		}
	}
	return nil
}

func extract(entry *zip.File, path string) error {
	source, err := entry.Open()
	if err != nil {
		return err
	}
	defer source.Close()
	target, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	_, copyErr := io.Copy(target, source)
	closeErr := target.Close()
	if copyErr != nil {
		return copyErr
	}
	return closeErr
}

func run() error {
	root, err := os.MkdirTemp("", "HappyWanFrameRepair-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(root)
	if err = unpack(root); err != nil {
		return err
	}
	args := []string{"-B", filepath.Join(root, "app.py")}
	if len(os.Args) == 2 {
		input, err := filepath.Abs(os.Args[1])
		if err != nil {
			return err
		}
		args = append(args, input)
	}
	child := exec.Command(filepath.Join(root, "pythonw.exe"), args...)
	child.Dir = root
	child.Env = append(os.Environ(),
		"TCL_LIBRARY="+filepath.Join(root, "tcl", "tcl8.6"),
		"TK_LIBRARY="+filepath.Join(root, "tcl", "tk8.6"),
	)
	child.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if output, err := child.CombinedOutput(); err != nil {
		return fmt.Errorf("Could not start or run the application: %w\n%s", err, strings.TrimSpace(string(output)))
	}
	return nil
}

func main() {
	if err := run(); err != nil {
		message, _ := syscall.UTF16PtrFromString(strings.ReplaceAll(err.Error(), "\x00", " "))
		title, _ := syscall.UTF16PtrFromString("HappyWan Frame Repair")
		dialog := syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW")
		dialog.Call(0, uintptr(unsafe.Pointer(message)), uintptr(unsafe.Pointer(title)), 0x10)
		runtime.KeepAlive(message)
		runtime.KeepAlive(title)
		os.Exit(1)
	}
}
