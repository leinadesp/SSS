#!/usr/bin/env python3
# =====================================================================
# qr.py  -  Versión 1.0
# Generador mínimo de códigos QR (sin librerías externas).
# Modo byte, corrección de errores M, versiones 1 a 6 (hasta unos 100
# caracteres: de sobra para la URL de un repositorio).
#
# Uso:      python3 qr.py "https://github.com/usuario/repositorio"
# Salida:   código SVG por pantalla
# Permisos: chmod 644 (no hace falta ejecutarlo directamente)
# =====================================================================
import sys

# versión: (palabras de datos por bloque, bloques, palabras de corrección por bloque, centros de alineación)
VERSIONES = {
    1: (16, 1, 10, []),
    2: (28, 1, 16, [6, 18]),
    3: (44, 1, 26, [6, 22]),
    4: (32, 2, 18, [6, 26]),
    5: (43, 2, 24, [6, 30]),
    6: (27, 4, 16, [6, 34]),
}

# --- Campo de Galois GF(256), polinomio 0x11D --------------------------
EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]

def mul(a, b):
    return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]

def generador(n):
    g = [1]
    for i in range(n):
        sig = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            sig[j] ^= c
            sig[j + 1] ^= mul(c, EXP[i])
        g = sig
    return g

def correccion(datos, n):
    g = generador(n)
    resto = list(datos) + [0] * n
    for i in range(len(datos)):
        c = resto[i]
        if c:
            for j in range(1, len(g)):
                resto[i + j] ^= mul(g[j], c)
    return resto[len(datos):]

def codewords(texto):
    datos = texto.encode("utf-8")
    for v, (dpb, bloques, ecb, _) in VERSIONES.items():
        total = dpb * bloques
        if len(datos) + 2 <= total:   # 4 bits de modo + 8 de longitud + datos + terminador
            break
    else:
        raise ValueError("Texto demasiado largo (máximo unos 100 caracteres)")
    bits = "0100" + format(len(datos), "08b") + "".join(format(b, "08b") for b in datos)
    bits += "0" * min(4, total * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    cw = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    relleno = [0xEC, 0x11]
    while len(cw) < total:
        cw.append(relleno[(len(cw) - len(bits) // 8) % 2])
    bl = [cw[i * dpb:(i + 1) * dpb] for i in range(bloques)]
    ec = [correccion(b, ecb) for b in bl]
    out = []
    for i in range(dpb):
        out += [b[i] for b in bl]
    for i in range(ecb):
        out += [e[i] for e in ec]
    return v, out

def matriz(version, cw, mascara):
    n = 17 + 4 * version
    m = [[0] * n for _ in range(n)]
    fn = [[False] * n for _ in range(n)]   # módulos de función (no se enmascaran)

    def poner(x, y, val):
        if 0 <= x < n and 0 <= y < n:
            m[y][x] = int(val)
            fn[y][x] = True

    def buscador(cx, cy):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                d = max(abs(dx), abs(dy))
                poner(cx + dx, cy + dy, d not in (2, 4))

    for i in range(n):
        poner(6, i, i % 2 == 0)
        poner(i, 6, i % 2 == 0)
    buscador(3, 3); buscador(n - 4, 3); buscador(3, n - 4)
    cen = VERSIONES[version][3]
    for cy in cen:
        for cx in cen:
            if (cx, cy) in ((6, 6), (6, cen[-1]), (cen[-1], 6)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    poner(cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)
    # módulo oscuro y reserva de la zona de formato
    poner(8, n - 8, 1)
    for i in range(9):
        if i != 6:                      # el 6 es el patrón de sincronización
            poner(8, i, 0); poner(i, 8, 0)
    for i in range(8):
        poner(n - 1 - i, 8, 0); poner(8, n - 1 - i, 0)
    poner(8, n - 8, 1)

    # datos en zigzag
    bits = [(c >> (7 - i)) & 1 for c in cw for i in range(8)]
    k = 0
    x = n - 1
    arriba = True
    while x > 0:
        if x == 6:
            x -= 1
        ys = range(n - 1, -1, -1) if arriba else range(n)
        for y in ys:
            for dx in (0, 1):
                xx = x - dx
                if not fn[y][xx]:
                    b = bits[k] if k < len(bits) else 0
                    k += 1
                    cond = [(xx + y) % 2 == 0, y % 2 == 0, xx % 3 == 0, (xx + y) % 3 == 0,
                            (y // 2 + xx // 3) % 2 == 0, (xx * y) % 2 + (xx * y) % 3 == 0,
                            ((xx * y) % 2 + (xx * y) % 3) % 2 == 0, ((xx + y) % 2 + (xx * y) % 3) % 2 == 0][mascara]
                    m[y][xx] = b ^ int(cond)
        x -= 2
        arriba = not arriba

    # información de formato (corrección M = 00)
    d = (0b00 << 3) | mascara
    r = d << 10
    for i in range(14, 9, -1):
        if (r >> i) & 1:
            r ^= 0x537 << (i - 10)
    f = ((d << 10) | r) ^ 0x5412
    bit = lambda i: (f >> i) & 1
    for i in range(6):
        m[i][8] = bit(i)
    m[7][8] = bit(6); m[8][8] = bit(7); m[8][7] = bit(8)
    for i in range(9, 15):
        m[8][14 - i] = bit(i)
    for i in range(8):
        m[8][n - 1 - i] = bit(i)
    for i in range(8, 15):
        m[n - 15 + i][8] = bit(i)
    m[n - 8][8] = 1
    return m

def penalizacion(m):
    n = len(m)
    p = 0
    for fila in list(m) + [list(c) for c in zip(*m)]:
        i = 0
        while i < n:
            j = i
            while j < n and fila[j] == fila[i]:
                j += 1
            if j - i >= 5:
                p += 3 + (j - i - 5)
            i = j
    for y in range(n - 1):
        for x in range(n - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                p += 3
    oscuros = sum(map(sum, m))
    p += 10 * (abs(oscuros * 20 - n * n * 10) // (n * n))
    return p

def crear(texto):
    version, cw = codewords(texto)
    return min((matriz(version, cw, k) for k in range(8)), key=penalizacion)

def svg(texto, modulo=8, borde=4, color="#000", fondo="#fff"):
    m = crear(texto)
    n = len(m)
    t = (n + 2 * borde) * modulo
    celdas = "".join(f'<rect x="{(x + borde) * modulo}" y="{(y + borde) * modulo}" width="{modulo}" height="{modulo}"/>'
                     for y in range(n) for x in range(n) if m[y][x])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {t} {t}" role="img" aria-label="Código QR del repositorio">'
            f'<rect width="{t}" height="{t}" fill="{fondo}"/><g fill="{color}">{celdas}</g></svg>')

if __name__ == "__main__":
    print(svg(sys.argv[1]))
