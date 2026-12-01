# -*- coding: utf-8 -*-
"""
High-Resolution Typography Book Cover Generator for Novel Translation Workbench
Creates publication-quality, 1600x2400 responsive book covers for pure Chinese and bilingual editions.
"""

import os, sys, argparse
from PIL import Image, ImageDraw, ImageFont

FONT_SERIF_BOLD = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
FONT_SANS_BOLD = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
FONT_SANS_REG = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'

def create_cover(title, subtitle, author, translator, edition_type, output_path, genre_tag='LITERARY TRANSLATION · NOVEL'):
    width, height = 1600, 2400
    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)
    
    # 1. Background Gradient (deep twilight navy to royal amethyst to dark night)
    top_color = (15, 23, 42)      # #0f172a
    mid_color = (46, 16, 101)     # #2e1065
    bottom_color = (19, 15, 38)   # #130f26
    
    for y in range(height):
        t = y / height
        if t < 0.5:
            factor = t / 0.5
            r = int(top_color[0] + (mid_color[0] - top_color[0]) * factor)
            g = int(top_color[1] + (mid_color[1] - top_color[1]) * factor)
            b = int(top_color[2] + (mid_color[2] - top_color[2]) * factor)
        else:
            factor = (t - 0.5) / 0.5
            r = int(mid_color[0] + (bottom_color[0] - mid_color[0]) * factor)
            g = int(mid_color[1] + (bottom_color[1] - mid_color[1]) * factor)
            b = int(mid_color[2] + (bottom_color[2] - mid_color[2]) * factor)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
        
    # 2. Decorative borders
    margin = 80
    border_gold = (212, 175, 55)
    
    draw.rectangle([margin, margin, width - margin, height - margin], outline=border_gold, width=3)
    inner_margin = margin + 24
    draw.rectangle([inner_margin, inner_margin, width - inner_margin, height - inner_margin], outline=(160, 130, 200), width=1)
    
    corner_len = 50
    for cx, cy in [(margin, margin), (width - margin, margin), (margin, height - margin), (width - margin, height - margin)]:
        sx = 1 if cx == margin else -1
        sy = 1 if cy == margin else -1
        draw.line([(cx, cy + sy * corner_len), (cx, cy), (cx + sx * corner_len, cy)], fill=border_gold, width=6)
        
    # 3. Top Tag
    f_tag = ImageFont.truetype(FONT_SANS_REG, 36)
    bbox = draw.textbbox((0, 0), genre_tag, font=f_tag)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, 260), genre_tag, font=f_tag, fill=(190, 180, 220))
    
    draw.line([(width // 2 - 200, 340), (width // 2 + 200, 340)], fill=border_gold, width=2)
    draw.polygon([(width//2 - 6, 340), (width//2, 334), (width//2 + 6, 340), (width//2, 346)], fill=border_gold)
    
    # 4. Main Title
    title_size = 132 if len(title) <= 8 else 104
    f_title = ImageFont.truetype(FONT_SERIF_BOLD, title_size)
    bbox = draw.textbbox((0, 0), title, font=f_title)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, 520), title, font=f_title, fill=(255, 255, 255))
    
    # 5. Subtitle
    if subtitle:
        f_sub = ImageFont.truetype(FONT_SERIF_BOLD, 52)
        bbox = draw.textbbox((0, 0), subtitle, font=f_sub)
        draw.text(((width - (bbox[2] - bbox[0])) // 2, 700), subtitle, font=f_sub, fill=(230, 210, 255))
        
    # 6. Center Emblem
    emblem_top = 880
    emblem_box_w = 720
    emblem_box_h = 420
    emblem_left = (width - emblem_box_w) // 2
    
    overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    ol_draw = ImageDraw.Draw(overlay)
    ol_draw.rectangle([emblem_left, emblem_top, emblem_left + emblem_box_w, emblem_top + emblem_box_h],
                      fill=(20, 15, 35, 160), outline=(212, 175, 55, 200), width=2)
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    
    f_edition = ImageFont.truetype(FONT_SANS_BOLD, 58)
    if edition_type == 'zh':
        ed_text = '纯 中 文 典 藏 版'
        ed_sub = 'Complete Chinese Edition'
    else:
        ed_text = '英 中 双 语 对 照 版'
        ed_sub = 'Bilingual Parallel Edition'
        
    bbox = draw.textbbox((0, 0), ed_text, font=f_edition)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, emblem_top + 100), ed_text, font=f_edition, fill=(255, 225, 120))
    
    f_ed_sub = ImageFont.truetype(FONT_SANS_REG, 36)
    bbox = draw.textbbox((0, 0), ed_sub, font=f_ed_sub)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, emblem_top + 200), ed_sub, font=f_ed_sub, fill=(200, 190, 225))
    
    f_spec = ImageFont.truetype(FONT_SANS_REG, 32)
    spec_text = '1:1 对等严谨译制 · 全本典藏'
    bbox = draw.textbbox((0, 0), spec_text, font=f_spec)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, emblem_top + 280), spec_text, font=f_spec, fill=(180, 170, 200))
    
    # 7. Author & Translator Area
    draw.line([(width // 2 - 250, 1750), (width // 2 + 250, 1750)], fill=border_gold, width=2)
    
    f_auth_label = ImageFont.truetype(FONT_SANS_REG, 34)
    f_auth_val = ImageFont.truetype(FONT_SERIF_BOLD, 44)
    
    al_text = '原 著 (Author)'
    bbox_al = draw.textbbox((0, 0), al_text, font=f_auth_label)
    bbox_av = draw.textbbox((0, 0), author, font=f_auth_val)
    draw.text(((width - (bbox_al[2] - bbox_al[0])) // 2, 1810), al_text, font=f_auth_label, fill=(180, 170, 200))
    draw.text(((width - (bbox_av[2] - bbox_av[0])) // 2, 1860), author, font=f_auth_val, fill=(255, 255, 255))
    
    tl_text = '翻 译 / 审 校 (Translation & Review)'
    bbox_tl = draw.textbbox((0, 0), tl_text, font=f_auth_label)
    bbox_tv = draw.textbbox((0, 0), translator, font=f_auth_val)
    draw.text(((width - (bbox_tl[2] - bbox_tl[0])) // 2, 1970), tl_text, font=f_auth_label, fill=(180, 170, 200))
    draw.text(((width - (bbox_tv[2] - bbox_tv[0])) // 2, 2020), translator, font=f_auth_val, fill=(255, 240, 180))
    
    # 8. Footer
    f_foot = ImageFont.truetype(FONT_SANS_REG, 28)
    foot_text = 'EPUB3 REFLOWABLE EDITION · DIGITAL MASTERWORK'
    bbox = draw.textbbox((0, 0), foot_text, font=f_foot)
    draw.text(((width - (bbox[2] - bbox[0])) // 2, 2180), foot_text, font=f_foot, fill=(140, 130, 165))
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path, 'JPEG', quality=95)
    print(f'Generated cover: {output_path} ({os.path.getsize(output_path)} bytes)')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate High-Res Book Covers')
    parser.add_argument('--title', required=True)
    parser.add_argument('--subtitle', default='')
    parser.add_argument('--author', required=True)
    parser.add_argument('--translator', default='Novel Translation Workbench')
    parser.add_argument('--edition', choices=['zh', 'bilingual'], required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    
    create_cover(args.title, args.subtitle, args.author, args.translator, args.edition, args.output)
