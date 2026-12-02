# 🧠 SimulaPsy

Yapay zekâ destekli standart hasta simülasyonu. Psikoloji öğrencileri sanal bir danışanla ilk klinik görüşmeyi yazarak ya da **sesli** olarak yapar.

## Özellikler
- 🎤 **Sesli mesaj:** Mesaj kutusundaki mikrofonla konuşulur, konuşma Gemini ile yazıya dökülüp mesaj olarak gönderilir.
- 🧩 Sade arayüz: yan panel ve danışan bilgi kartı yok, yalnızca görüşme ekranı.
- 👤 Öğrenci adı ve numarasıyla giriş.
- 📄 Görüşme bitince dökümü `.txt` olarak indirme (öğrenci, danışan, tarih, süre ve tüm konuşma).
- 🗂️ Çoklu hasta altyapısı: her vaka `hastalar/` klasöründe ayrı bir dosya.
- Mevcut vaka: **Murat Yılmaz** (depresif belirtilerle başvuran 42 yaşında öğretmen).

## Dosya yapısı
```
app.py                     # Uygulama
hastalar/__init__.py       # Hasta listesi + tüm vakalara eklenen ortak yazışma kuralları
hastalar/murat_yilmaz.py   # Murat Yılmaz vakası (prompt + danışan dosyası)
requirements.txt
.streamlit/config.toml     # Tema
.streamlit/secrets.toml.example
```

## Yeni hasta eklemek
1. `hastalar/murat_yilmaz.py` dosyasını kopyala, yeni adla kaydet (ör. `ayse_kaya.py`).
2. İçindeki `id`, `ad`, `avatar` ve `prompt` alanlarını doldur.
3. `hastalar/__init__.py` içinde içe aktarıp listeye ekle:
   ```python
   from hastalar.ayse_kaya import HASTA as AYSE_KAYA
   HASTALAR = {h["id"]: h for h in [MURAT_YILMAZ, AYSE_KAYA]}
   ```

## Yerelde çalıştırma
```bash
pip install -r requirements.txt
# .streamlit/secrets.toml.example dosyasını secrets.toml olarak kopyala, anahtarını yaz
streamlit run app.py
```

## Teknik notlar
- Gemini için güncel `google-genai` kütüphanesi kullanılır (eski `google-generativeai` emekliye ayrıldı).
- Model otomatik seçilir: önce `GEMINI_MODEL` (secrets'ta varsa), sonra `gemini-flash-latest`, `gemini-2.5-flash`, olmazsa erişilebilen ilk uygun flash modeli.
- Kota (429) veya sunucu (503) hatasında otomatik olarak 2 kez daha denenir.
- Mikrofon yalnızca HTTPS üzerinde çalışır (Streamlit Cloud HTTPS'tir).
