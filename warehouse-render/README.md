# 倉庫裡的補佳樂

用 Blender(Cycles 路徑追蹤)渲染的藥品倉庫:貨架上疊滿藥盒,有一格整排掉到地上。

| 走道全景 | 貼地視角 |
|---|---|
| ![走道全景](aisle.png) | ![貼地視角](floor.png) |

## 檔案

- `aisle.png`、`floor.png`:成品,2560×1440
- `warehouse.blend`:完整場景,貼圖已打包。鏡頭是 `cam_aisle` 和 `cam_floor`
- `src/`:產生整個場景的 Python 腳本

## 重新產生

需要 `bpy` 5.3、`pillow`、`numpy`,以及 Inter 和文泉驛正黑兩套字型(路徑寫在 `textures.py` 開頭)。

```bash
cd warehouse-render/src
python textures.py
python scene.py --w 320 --h 180 --spp 4 --save warehouse.blend
python render.py 80 100 aisle="-.62,-.46,1.02,.24,1.6,.44,26,.28,1.1,.12,4.5,-.02" floor="-.40,.05,.38,.24,1.5,.40,25,.16,.85,.06,3.6,.02"
python post.py aisle.png floor.png
```

掉落的位置來自剛體模擬,結果存在 `sim.json`。要重新模擬就先跑一次 `python scene.py --resim`。

## 說明

- 盒面、紙箱和標示都是為這個場景自行設計的示意包裝,不是原廠包裝,也沒有使用原廠標誌。
- 批號、效期和條碼都是虛構的。
