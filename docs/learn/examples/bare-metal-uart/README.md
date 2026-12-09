# Bare-metal UART example · Bare-Metal-UART-Beispiel

**EN:** a 10-line AArch64 program that prints a text by storing bytes to the PL011
UART's data register at `0x0900_0000`, with no operating system. Used in
[A1](../../en/explanation/a1-what-a-cpu-is.md), [A2](../../en/explanation/a2-how-software-reaches-hardware.md)
and [Tutorial 1](../../en/tutorials/t1-first-boot.md).

**DE:** ein 10-Zeilen-AArch64-Programm, das einen Text ausgibt, indem es Bytes in das
Datenregister des PL011-UARTs bei `0x0900_0000` schreibt, ganz ohne Betriebssystem.
Verwendet in [A1](../../de/erklaerung/a1-was-eine-cpu-ist.md),
[A2](../../de/erklaerung/a2-wie-software-die-hardware-erreicht.md) und
[Tutorial 1](../../de/tutorials/t1-erster-boot.md).

```bash
aarch64-linux-gnu-as -o hello.o hello.S
aarch64-linux-gnu-ld -Ttext=0x40000000 -o hello.elf hello.o
aarch64-linux-gnu-objdump -d hello.elf          # machine code · Maschinencode
qemu-system-aarch64 -M virt -cpu cortex-a76 -nographic -kernel hello.elf
# quit · beenden: Ctrl-A, x
```

Expected output · Erwartete Ausgabe:

```text
Hello from a CPU store instruction!
```

`hello.o` and `hello.elf` are build outputs; delete them when you're done.
`hello.o` und `hello.elf` sind Build-Ergebnisse; lösche sie, wenn du fertig bist.
