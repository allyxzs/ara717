#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): arquivo de fichário."""
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTES = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def fonte(tam, mono=False):
    for caminho in ([MONO] if mono else FONTES):
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tam)
    return ImageFont.load_default()


FICHAS = [("produtos  SELECT * ... LIKE '%cadeira%'", 53, (176, 58, 46)),
          ("pedido_itens  [N+1 x6]  pedido_id = ?", 35, (176, 58, 46)),
          ("pedidos  JOIN sem ON (cartesiano)", 35, (176, 58, 46)),
          ("pedidos  cliente_id + criado_em", 25, (212, 160, 23)),
          ("clientes  LOWER(email) = ?", 18, (212, 160, 23))]


def cena(quadro=11):
    img = Image.new("RGB", (820, 460), (107, 79, 53))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([16, 16, 804, 444], 12, fill=(138, 106, 72), outline=(74, 55, 33), width=7)
    d.text((40, 32), "ARA 717 · Fichário do Auditor de Banco", font=fonte(26), fill=(247, 236, 210))
    d.text((40, 68), "13 consultas · 7 únicas · risco médio 23.7/100 · índice sugerido p/ pedidos",
           font=fonte(16), fill=(232, 217, 184))
    # gaveta aberta com fichas; a primeira ficha desliza para fora
    d.rounded_rectangle([40, 104, 780, 408], 10, fill=(93, 68, 41), outline=(74, 55, 33), width=4)
    deslize = int(26 * min(quadro, 6) / 6)
    for i, (rotulo, risco, cor) in enumerate(FICHAS):
        x = 64 + (deslize if i == 0 else 0)
        y = 122 + i * 56
        d.rounded_rectangle([x, y, x + 640, y + 46], 4, fill=(253, 246, 224), outline=(180, 155, 105))
        d.rectangle([x, y, x + 10, y + 46], fill=cor)
        d.text((x + 24, y + 12), rotulo, font=fonte(16, mono=True), fill=(61, 44, 28))
        d.text((x + 578, y + 8), str(risco), font=fonte(24), fill=cor)
    # carimbo N+1 que aparece/desce sobre a segunda ficha
    if quadro >= 4:
        queda = max(0, 14 - (quadro - 4) * 3)
        cx, cy = 500, 170 - queda
        d.rounded_rectangle([cx, cy, cx + 96, cy + 40], 6, outline=(176, 58, 46), width=4)
        d.text((cx + 16, cy + 8), "N+1", font=fonte(22), fill=(176, 58, 46))
    d.text((40, 418), "127.0.0.1:7170 · nenhum banco é acessado", font=fonte(14, mono=True),
           fill=(247, 236, 210))
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(11).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(i) for i in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("assets do ARA 717 gerados")


if __name__ == "__main__":
    main()
