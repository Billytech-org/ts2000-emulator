# make            native command-line engine (needs a C compiler)
# make wasm       browser engine (needs zig: pip install ziglang)
CFLAGS=-O3 -Wall -Wno-misleading-indentation -Wno-parentheses
ZIG?=python3 -m ziglang
ts2kemu: cli.c machine.c h8s.c h8s.h machine.h
	$(CC) $(CFLAGS) -o $@ cli.c machine.c h8s.c
wasm: engine.wasm
engine.wasm: web.c machine.c h8s.c h8s.h machine.h
	$(ZIG) cc -target wasm32-wasi -mexec-model=reactor -DTS2K_WEB $(CFLAGS) -flto -s -Wl,--export-memory -o $@ web.c machine.c h8s.c
clean:
	rm -f ts2kemu engine.wasm
.PHONY: wasm clean
