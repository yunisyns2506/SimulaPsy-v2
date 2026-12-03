# 🧠 SimulaPsy

**Yapay zekâ destekli standart hasta simülasyonu.** Psikoloji öğrencileri ve yeni mezunlar, sanal bir danışanla ilk klinik görüşmeyi konuşarak ya da yazarak yapar.

🔗 **Site:** https://simulapsy-v2.streamlit.app

---

## Şu an sitede neler var?

| Özellik | Durum |
|---|---|
| Sanal danışan **Murat Yılmaz** (depresif belirtilerle başvuran 42 yaşında öğretmen) | ✅ Çalışıyor |
| Murat, PDF'teki son prompt'a birebir bağlı; rolden çıkmıyor, bilgi uydurmuyor | ✅ |
| Öğrencinin iletişim tarzına göre tepki (empatik → açılır, kapalı soru → kısa, yargılayıcı → içine kapanır) | ✅ |
| **Sesli giriş:** öğrenci konuştukça yazı mesaj kutusuna canlı akar, kontrol edip gönderir | ✅ |
| Murat yalnızca **yazılı** cevap verir (sesli cevap yok) | ✅ |
| Davranışlar parantez içinde gösterilir, örn. *(gözleri doluyor)* | ✅ |
| Sade arayüz, telefonda ve bilgisayarda çalışır | ✅ |
| Her görüşme **otomatik olarak Google E-Tablo'ya kaydedilir** (her mesajdan sonra) | ✅ |
| "Görüşmeyi Bitir" butonu (yanlışlıkla basılmasın diye onay sorar) | ✅ |
| Gorilla ile bağlanabilir altyapı (katılımcı kimliği linkten okunur) | ✅ |

> Mikrofon en iyi **Chrome**'da çalışır. Canlı yazma çalışmazsa site otomatik olarak yedek ses kaydına geçer (konuş → bitince yazıya dökülür).

---

## Araştırma sitesi (geliştirme aşamasında)

Araştırma planına (Yöntem PDF'i) göre site, Gorilla'ya gerek kalmadan tüm deneyi tek bir yerde yürütecek şekilde genişletilecek:

1. **Giriş şifresi:** Sadece araştırmacıların bildiği şifreyle açılır.
2. **Katılımcı kodu:** Site her katılımcıya `K0011` gibi bir kod verir (son rakam grubu gösterir). 4 hafta sonraki izlem testinde aynı kodla geri dönülür.
3. **Onam ve Kişisel Bilgi Formu:** Dahil edilme ölçütlerine uymayanlar gruba atanmadan bitiş sayfasına yönlendirilir.
4. **Ön test:** DSKÖ, GKDL, PDÖÖ.
5. **Rastgele ve dengeli atama:** 3 grup × 40 kişi.
   - **Deney:** SimulaPsy ile Murat Yılmaz görüşmesi
   - **Pozitif Kontrol:** Bilgilendirme metni + 8 soruluk çoktan seçmeli vaka formu
   - **Aktif Kontrol:** Tetris
6. **Son test:** DSKÖ, GKDL, PDÖÖ + SUS (yalnızca Deney ve Pozitif Kontrol).
7. **İzlem testi:** 4 hafta sonra aynı kodla.
8. **Çıktılar:** Tüm veriler Google E-Tablo'da ayrı sayfalarda (katılımcılar, ön/son/izlem testleri, görüşme dökümleri, Tetris), Excel/SPSS'e aktarılabilir.

Katılımcı hangi grupta olduğunu ekranda görmez; üç grup da aynı tasarımı görür.

---

## Nasıl çalışıyor? (kısaca)

- **Arayüz:** Python + Streamlit
- **Yapay zekâ:** Google Gemini API
- **Sesli giriş:** Tarayıcının konuşma tanıma özelliği (Chrome'da Google'ın servisi) sesi metne çevirir; yalnızca metin Gemini'ye gönderilir, ses kaydı saklanmaz.
- **Kayıt:** Google E-Tablo (Apps Script)
- **Yayın:** Streamlit Community Cloud. GitHub'a yüklenen her değişiklik siteye otomatik yansır.

---

## Dosyalar

```
app.py                     # Sitenin kendisi
hastalar/murat_yilmaz.py   # Murat Yılmaz vakası (prompt)
hastalar/__init__.py       # Hasta listesi + tüm vakalara eklenen yazışma kuralları
google_sheets_kodu.gs      # E-Tablo'ya yapıştırılan kayıt kodu
requirements.txt           # Sunucuya kurulacak programlar
.streamlit/config.toml     # Renk ve tema ayarları
```

**⚠️ Ekip için:** Lütfen dosyaları doğrudan değiştirmeyin; site her değişiklikte kendini güncellediği için hata siteyi durdurabilir. İstek ve önerilerinizi **Issues** sekmesine yazın.

---

## Teknik notlar (geliştirici için)

- Model otomatik seçilir: önce `GEMINI_MODEL` (Secrets'ta varsa), sonra `gemini-flash-latest`, `gemini-2.5-flash`.
- Kota (429) veya sunucu (503) hatasında otomatik olarak 2 kez daha denenir.
- Gerekli Secrets: `GEMINI_API_KEY`, `SHEETS_URL`, `SHEETS_TOKEN`.
- Yeni hasta eklemek: `hastalar/` klasörüne `murat_yilmaz.py` örneğinde yeni dosya açıp `hastalar/__init__.py` içindeki listeye eklemek yeterli.
- Gorilla Redirect Node: URL `https://simulapsy-v2.streamlit.app/`, PublicID parametresi `id`, Completion Token parametresi `completion_token`.
