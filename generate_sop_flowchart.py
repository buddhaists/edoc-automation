# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont
import os

def create_sop_chart():
    # 2x 高解析度繪製再縮小或直接高解析度輸出
    # 畫布寬度 900px，適應現代高解析螢幕
    canvas_w = 900
    
    font_bold = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 26)
    font_reg = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 22)
    font_single = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 24)
    
    # 定義所有節點 (type, title, subtitle / single_text, box_width_type)
    nodes = [
        {'type': 'single', 'text': '啟動處理流程 (對話呼叫 / 雙擊批次檔 / 自然語言)'},
        {'type': 'single', 'text': '【安全預檢】DPAPI 安全解密與初次個人處室引導'},
        {'type': 'single', 'text': '自動登入公文系統並進入待辦清單 (重用 CDP 常駐視窗)'},
        {'type': 'single', 'text': '掃描「待處理」匣公文，預判處室分類號與智慧建議擬辦'},
        {
            'type': 'step',
            'title': '【步驟 1：呈現清單】',
            'desc': '列出文號、來文機關、期限、預判分類與建議擬辦供您確認'
        },
        {
            'type': 'step',
            'title': '【步驟 2：自主挑選】',
            'desc': '指定處理公文、自訂擬辦或套用快捷代號 (@1~@7 / 快捷字)'
        },
        {'type': 'single', 'text': '針對選定公文執行簽辦作業 (預檢讀卡機與 IC 卡狀態)'},
        {
            'type': 'step',
            'title': '【步驟 3：檔案備份】',
            'desc': '下載本文 PDF 與所有附件 (ZIP 解壓縮) 至個人指定備份路徑'
        },
        {
            'type': 'step',
            'title': '【步驟 4：簡易簽辦】',
            'desc': '加入空白公文稿，填入智慧建議或自訂簽核擬辦意見'
        },
        {
            'type': 'step',
            'title': '【步驟 5：智慧分類】',
            'desc': '自動帶入處室對應分類號 (教/學/總/輔/人/主/資) 與法定年限'
        },
        {
            'type': 'step',
            'title': '【步驟 6：送請簽核】',
            'desc': '依處室設定送請指定主管 (主任/校長) 或執行歸檔/辦畢'
        },
        {
            'type': 'step',
            'title': '【步驟 7：憑證簽章】',
            'desc': '自動帶入 Windows DPAPI 加密保護之自然人憑證 PIN 碼完成加簽送出'
        },
        {
            'type': 'step',
            'title': '【步驟 8：產出清單】',
            'desc': '自動累加合併產出當天日期之簽辦清單 (Excel / CSV / Markdown)'
        }
    ]

    # 計算各節點尺寸與整體高度
    box_w_step = 820
    box_w_single = 680
    box_gap = 42 # 框與框垂直距離
    top_margin = 40
    bottom_margin = 40
    
    # 預先計算高度
    total_h = top_margin
    node_heights = []
    
    for n in nodes:
        if n['type'] == 'single':
            h = 64
        else:
            h = 92
        node_heights.append(h)
        total_h += h + box_gap
    total_h = total_h - box_gap + bottom_margin

    # 建立純白背景圖片
    img = Image.new('RGB', (canvas_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    border_color = (70, 70, 70)
    line_color = (70, 70, 70)
    text_color = (30, 30, 30)

    # 繪製方框之間的連接線 (垂直居中線)
    curr_y = top_margin
    centers_y = []
    
    for i, n in enumerate(nodes):
        h = node_heights[i]
        centers_y.append((curr_y, curr_y + h))
        curr_y += h + box_gap

    # 畫所有貫穿線段
    for i in range(len(centers_y) - 1):
        y_start = centers_y[i][1]
        y_end = centers_y[i+1][0]
        draw.line([(canvas_w // 2, y_start), (canvas_w // 2, y_end)], fill=line_color, width=2)

    # 繪製各方框與文字
    curr_y = top_margin
    for i, n in enumerate(nodes):
        h = node_heights[i]
        if n['type'] == 'single':
            w = box_w_single
        else:
            w = box_w_step
        
        x0 = (canvas_w - w) // 2
        y0 = curr_y
        x1 = x0 + w
        y1 = y0 + h

        # 填白底覆蓋線條，並畫矩形黑框
        draw.rectangle([x0, y0, x1, y1], fill=(255, 255, 255), outline=border_color, width=2)

        if n['type'] == 'single':
            # 單行置中文字
            text = n['text']
            bbox = draw.textbbox((0, 0), text, font=font_single)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = (canvas_w - tw) // 2
            ty = y0 + (h - th) // 2 - 2
            draw.text((tx, ty), text, fill=text_color, font=font_single)
        else:
            # 雙行步驟文字
            title = n['title']
            desc = n['desc']
            bbox_t = draw.textbbox((0, 0), title, font=font_bold)
            tw_t = bbox_t[2] - bbox_t[0]
            th_t = bbox_t[3] - bbox_t[1]

            bbox_d = draw.textbbox((0, 0), desc, font=font_reg)
            tw_d = bbox_d[2] - bbox_d[0]
            th_d = bbox_d[3] - bbox_d[1]

            spacing = 10
            content_h = th_t + spacing + th_d
            start_y = y0 + (h - content_h) // 2 - 2

            draw.text(((canvas_w - tw_t) // 2, start_y), title, fill=text_color, font=font_bold)
            draw.text(((canvas_w - tw_d) // 2, start_y + th_t + spacing), desc, fill=text_color, font=font_reg)

        curr_y += h + box_gap

    output_path = '最新公文處理流程SOP流程圖.png'
    img.save(output_path, dpi=(300, 300))
    print('Generated:', output_path, img.size)

create_sop_chart()
