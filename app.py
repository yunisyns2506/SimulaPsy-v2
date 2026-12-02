"""SimulaPsy – Yapay Zekâ Destekli Standart Hasta Simülasyonu."""

import hashlib
import json
import threading
import time
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

import streamlit as st
from google import genai
from google.genai import errors, types

from hastalar import HASTALAR, sistem_promptu

TR_SAAT = timezone(timedelta(hours=3))
TERAPIST_AVATAR = "🧑‍⚕️"

CANLI_MIKROFON = """<!DOCTYPE html><html><body><script>
(function () {
  const P = window.parent, D = P.document;
  if (P.__canliMikrofon) return;               // her yeniden çizimde tekrar kurma
  const SR = P.SpeechRecognition || P.webkitSpeechRecognition;
  if (!SR) return;                              // tarayıcı desteklemiyorsa Gemini mikrofonu kalır
  P.__canliMikrofon = true;

  const stil = D.createElement('style');
  stil.textContent = `
    [data-testid="stChatInput"] button[aria-label="Start recording"] {display:none !important;}
    .canli-mik {border:none; background:transparent; cursor:pointer; width:34px; height:34px;
      border-radius:8px; display:flex; align-items:center; justify-content:center;
      color:#6b7785; flex-shrink:0; padding:0;}
    .canli-mik:hover {background:rgba(0,0,0,.06);}
    .canli-mik.aktif {background:#e5484d; color:#fff; animation:canliNabiz 1.2s infinite;}
    @keyframes canliNabiz {0%{box-shadow:0 0 0 0 rgba(229,72,77,.55)}
      70%{box-shadow:0 0 0 9px rgba(229,72,77,0)} 100%{box-shadow:0 0 0 0 rgba(229,72,77,0)}}`;
  D.head.appendChild(stil);

  const IKON = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="2" width="6" ' +
    'height="12" rx="3"/><path d="M5 10v1a7 7 0 0 0 14 0v-1"/><line x1="12" y1="18" x2="12" y2="22"/></svg>';
  const yazici = Object.getOwnPropertyDescriptor(P.HTMLTextAreaElement.prototype, 'value').set;
  let tanima = null, aktif = false, taban = '', kesin = '', buton = null;

  const kutu = () => D.querySelector('[data-testid="stChatInput"] textarea');
  function yaz(metin) {
    const ta = kutu(); if (!ta) return;
    yazici.call(ta, metin);
    ta.dispatchEvent(new P.Event('input', {bubbles: true}));
  }
  function butonGuncelle() {
    if (!buton) return;
    buton.classList.toggle('aktif', aktif);
    buton.title = aktif ? 'Dinliyorum… durdurmak için bas' : 'Konuşarak yaz';
  }
  function durdur() {
    aktif = false;
    if (tanima) { try { tanima.stop(); } catch (e) {} }
    butonGuncelle();
  }
  function vazgec() {                           // izin yoksa eski (Gemini) mikrofona dön
    durdur(); stil.remove(); if (buton) buton.remove();
    clearInterval(bekci); P.__canliMikrofon = false;
  }
  function baslat() {
    const ta = kutu(); if (!ta) return;
    taban = ta.value.trim() ? ta.value.replace(/\\s*$/, ' ') : '';
    kesin = '';
    tanima = new SR();
    tanima.lang = 'tr-TR'; tanima.continuous = true; tanima.interimResults = true;
    tanima.onresult = (e) => {
      if (!aktif) return;
      let ara = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) kesin += r[0].transcript + ' '; else ara += r[0].transcript;
      }
      yaz((taban + kesin + ara).replace(/\\s+/g, ' ').replace(/^\\s+/, ''));
    };
    tanima.onend = () => {                      // Chrome sessizlikte durur; dinleme açıksa devam et
      if (!aktif) return;
      taban = (taban + kesin).replace(/\\s*$/, ' '); kesin = '';
      try { tanima.start(); } catch (e) { aktif = false; butonGuncelle(); }
    };
    tanima.onerror = (e) => {
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') vazgec();
    };
    aktif = true;
    try { tanima.start(); } catch (e) { aktif = false; }
    butonGuncelle(); ta.focus();
  }

  function yerlestir() {                        // Streamlit kutuyu yeniden çizerse butonu geri koy
    const kayitBtn = D.querySelector('[data-testid="stChatInput"] button[aria-label="Start recording"]');
    if (!kayitBtn || (buton && buton.isConnected)) return;
    buton = D.createElement('button');
    buton.type = 'button'; buton.className = 'canli-mik'; buton.innerHTML = IKON;
    buton.addEventListener('click', (e) => { e.preventDefault(); aktif ? durdur() : baslat(); });
    kayitBtn.parentNode.insertBefore(buton, kayitBtn);
    butonGuncelle();
  }
  const bekci = setInterval(yerlestir, 400);
  yerlestir();

  // Mesaj gönderilirken dinlemeyi kapat ki gönderilen kutu tekrar dolmasın
  D.addEventListener('click', (e) => {
    if (e.target.closest && e.target.closest('[data-testid="stChatInput"] button[aria-label="Send message"]')) durdur();
  }, true);
  D.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && e.target === kutu()) durdur();
  }, true);
})();
</script></body></html>"""

st.set_page_config(page_title="SimulaPsy", page_icon="🧠", layout="centered")

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    [data-testid="stSidebarCollapsedControl"] {display:none;}
    .ses-etiket {font-size:0.75rem; color:#7a8794;}
    .st-key-canli_mikrofon {display:none;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- Gemini ----

@st.cache_resource
def gemini_istemcisi() -> genai.Client:
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


@st.cache_resource
def calisan_model() -> str:
    """Önce secrets'taki modeli, yoksa bilinen adları dener; olmazsa listeden seçer."""
    istemci = gemini_istemcisi()
    adaylar = [st.secrets.get("GEMINI_MODEL", ""), "gemini-flash-latest", "gemini-2.5-flash"]
    for ad in filter(None, adaylar):
        try:
            istemci.models.get(model=ad)
            return ad
        except Exception:
            continue
    uygunlar = []
    for m in istemci.models.list():
        ad = (m.name or "").removeprefix("models/")
        eylemler = m.supported_actions or []
        yasakli = ("image", "tts", "live", "audio", "embedding", "preview")
        if "generateContent" in eylemler and "flash" in ad and not any(y in ad for y in yasakli):
            uygunlar.append(ad)
    if not uygunlar:
        raise RuntimeError("API anahtarının erişebildiği uygun bir Gemini modeli bulunamadı.")
    uygunlar.sort(key=lambda a: ("lite" in a, a))
    return uygunlar[0]


GUVENLIK = [
    types.SafetySetting(category=k, threshold=types.HarmBlockThreshold.BLOCK_ONLY_HIGH)
    for k in (
        types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        types.HarmCategory.HARM_CATEGORY_HARASSMENT,
        types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
        types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
    )
]


def gemini_cagir(contents, config=None) -> str:
    """Kota (429) veya sunucu yoğunluğu (503) hatasında iki kez daha dener."""
    istemci = gemini_istemcisi()
    model = calisan_model()
    for deneme in range(3):
        try:
            yanit = istemci.models.generate_content(model=model, contents=contents, config=config)
            return (yanit.text or "").strip()
        except errors.APIError as hata:
            if hata.code in (429, 500, 503) and deneme < 2:
                time.sleep(4 * (deneme + 1))
                continue
            raise
    return ""


def sesi_yaziya_cevir(ses_bayt: bytes, mime: str) -> str:
    return gemini_cagir(
        [
            types.Part.from_bytes(data=ses_bayt, mime_type=mime or "audio/wav"),
            "Bu ses kaydı Türkçe konuşan bir psikoloji öğrencisine ait. Söylenenleri kelimesi "
            "kelimesine, noktalama işaretleriyle birlikte yazıya dök. Yorum, açıklama veya "
            "tırnak ekleme; yalnızca dökümü yaz. Kayıtta anlaşılır bir konuşma yoksa boş bırak.",
        ],
        types.GenerateContentConfig(temperature=0),
    )


def hasta_yaniti(hasta: dict, mesajlar: list) -> str:
    gecmis = [
        types.Content(
            role="user" if m["rol"] == "terapist" else "model",
            parts=[types.Part(text=m["metin"])],
        )
        for m in mesajlar
    ]
    return gemini_cagir(
        gecmis,
        types.GenerateContentConfig(
            system_instruction=sistem_promptu(hasta),
            temperature=0.7,
            safety_settings=GUVENLIK,
        ),
    )


def hata_mesaji(hata: Exception) -> str:
    kod = getattr(hata, "code", None)
    if kod == 429:
        return "Sistem şu an çok yoğun (kota doldu). Bir dakika bekleyip tekrar dene."
    if kod in (500, 503):
        return "Yapay zekâ sunucusu şu an yanıt vermiyor. Birazdan tekrar dene."
    if kod in (400, 401, 403):
        return "API anahtarı geçersiz ya da yetkisiz. Yöneticiye haber ver."
    return f"Beklenmeyen bir hata oluştu: {hata}"


# --------------------------------------------------------------- Durum -----

def gorusmeyi_sifirla():
    for anahtar in ("mesajlar", "baslangic", "bitis", "son_ses", "oturum_id"):
        st.session_state.pop(anahtar, None)


ss = st.session_state
ss.setdefault("ogrenci", None)
ss.setdefault("hasta_id", next(iter(HASTALAR)))
ss.setdefault("mesajlar", [])
ss.setdefault("baslangic", None)
ss.setdefault("bitis", None)
ss.setdefault("son_ses", None)

hasta = HASTALAR[ss.hasta_id]


def sure_metni(saniye: float) -> str:
    saniye = int(saniye)
    return f"{saniye // 60:02d}:{saniye % 60:02d}"


def dokum_metni() -> str:
    gecen = (ss.bitis or time.time()) - (ss.baslangic or time.time())
    bas = datetime.fromtimestamp(ss.baslangic or time.time(), TR_SAAT)
    satirlar = [
        "SimulaPsy – Görüşme Dökümü",
        "=" * 40,
        f"Öğrenci      : {ss.ogrenci['ad']}",
        f"Öğrenci No   : {ss.ogrenci['no']}",
        f"Danışan      : {hasta['ad']}",
        f"Tarih        : {bas:%d.%m.%Y %H:%M}",
        f"Görüşme süresi: {sure_metni(gecen)} (dk:sn)",
        f"Mesaj sayısı : {len(ss.mesajlar)}",
        "=" * 40,
        "",
    ]
    for m in ss.mesajlar:
        kim = "Terapist" if m["rol"] == "terapist" else hasta["ad"].split()[0]
        etiket = " [sesli]" if m.get("sesli") else ""
        satirlar.append(f"[{m['saat']}] {kim}{etiket}:")
        satirlar.append(m["metin"])
        satirlar.append("")
    return "\n".join(satirlar)


def dokum_dosya_adi() -> str:
    tarih = datetime.now(TR_SAAT).strftime("%Y%m%d_%H%M")
    return f"SimulaPsy_{ss.ogrenci['no']}_{hasta['id']}_{tarih}.txt"

# ------------------------------------------------------- Google Sheets kayıt --

def _sheets_gonder(url: str, veri: dict):
    """Arka planda çalışır; öğrenci beklemez. Başarısız olursa 3 kez dener."""
    istek_verisi = json.dumps(veri, ensure_ascii=False).encode("utf-8")
    for deneme in range(3):
        try:
            istek = urllib.request.Request(
                url, data=istek_verisi, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(istek, timeout=30) as yanit:
                if b"ok" in yanit.read(200):
                    return
        except Exception:
            pass
        time.sleep(3 * (deneme + 1))


def kaydet():
    """Görüşmenin tamamını tabloya yazar. Her mesajdan sonra çağrılır;
    satır oturum kimliğine göre güncellendiği için öğrenci sekmeyi kapatsa bile
    o ana kadarki konuşma kayıtlı kalır."""
    url = st.secrets.get("SHEETS_URL", "")
    if not url or not ss.mesajlar:
        return
    bas = datetime.fromtimestamp(ss.baslangic, TR_SAAT)
    bitis = datetime.fromtimestamp(ss.bitis, TR_SAAT) if ss.bitis else None
    gecen = (ss.bitis or time.time()) - ss.baslangic
    veri = {
        "token": st.secrets.get("SHEETS_TOKEN", ""),
        "oturum_id": ss.oturum_id,
        "durum": "Tamamlandı" if ss.bitis else "Devam ediyor",
        "ogrenci": ss.ogrenci["ad"],
        "no": ss.ogrenci["no"],
        "danisan": hasta["ad"],
        "baslangic": f"{bas:%d.%m.%Y %H:%M:%S}",
        "bitis": f"{bitis:%d.%m.%Y %H:%M:%S}" if bitis else "",
        "sure_dk": round(gecen / 60, 1),
        "mesaj_sayisi": len(ss.mesajlar),
        "sesli_mesaj": sum(1 for m in ss.mesajlar if m.get("sesli")),
        "dokum": dokum_metni(),
    }
    threading.Thread(target=_sheets_gonder, args=(url, veri), daemon=True).start()



# ------------------------------------------------------------ Giriş ekranı --

if ss.ogrenci is None:
    st.title("🧠 SimulaPsy")
    st.caption("Yapay Zekâ Destekli Standart Hasta Simülasyonu")
    st.write(
        "Bu uygulamada sanal bir danışanla ilk klinik görüşmeyi yapacaksın. "
        "Mesajlarını yazarak ya da mikrofona konuşarak gönderebilirsin."
    )
    with st.form("giris"):
        ad = st.text_input("Ad Soyad")
        no = st.text_input("Öğrenci Numarası")
        secilen = next(iter(HASTALAR))
        if len(HASTALAR) > 1:
            secilen = st.selectbox(
                "Danışan", options=list(HASTALAR), format_func=lambda k: HASTALAR[k]["ad"]
            )
        if st.form_submit_button("Görüşmeye Başla", type="primary", use_container_width=True):
            if not ad.strip() or not no.strip():
                st.error("Ad soyad ve öğrenci numarası zorunlu.")
            else:
                ss.ogrenci = {"ad": ad.strip(), "no": no.strip()}
                ss.hasta_id = secilen
                gorusmeyi_sifirla()
                ss.mesajlar = []
                st.rerun()
    st.stop()


# ------------------------------------------------------------ Ana ekran ----

ust_sol, ust_sag = st.columns([3, 1], vertical_alignment="center")
ust_sol.markdown(f"### {hasta['avatar']} {hasta['ad']}")
if ss.bitis is None and ss.mesajlar:
    if ust_sag.button("Görüşmeyi Bitir", use_container_width=True):
        ss.bitis = time.time()
        kaydet()
        st.rerun()

if not ss.mesajlar:
    st.caption(
        "Görüşmeyi sen başlatıyorsun. Mesajını yazabilir ya da mesaj kutusundaki "
        "🎤 simgesine basıp konuşabilirsin; konuşman mesaj kutusuna yazılır, kontrol edip gönderirsin."
    )

for m in ss.mesajlar:
    terapist = m["rol"] == "terapist"
    with st.chat_message("user" if terapist else "assistant",
                         avatar=TERAPIST_AVATAR if terapist else hasta["avatar"]):
        st.markdown(m["metin"])
        if m.get("sesli"):
            st.markdown('<span class="ses-etiket">🎙️ sesli mesaj</span>', unsafe_allow_html=True)


def simdi() -> str:
    return datetime.now(TR_SAAT).strftime("%H:%M:%S")


def mesaj_gonder(metin: str, sesli: bool):
    if ss.baslangic is None:
        ss.baslangic = time.time()
        ss.oturum_id = uuid.uuid4().hex[:12]
    ss.mesajlar.append({"rol": "terapist", "metin": metin, "sesli": sesli, "saat": simdi()})
    with st.chat_message("user", avatar=TERAPIST_AVATAR):
        st.markdown(metin)
        if sesli:
            st.markdown('<span class="ses-etiket">🎙️ sesli mesaj</span>', unsafe_allow_html=True)
    with st.chat_message("assistant", avatar=hasta["avatar"]):
        with st.spinner(f"{hasta['ad'].split()[0]} düşünüyor..."):
            try:
                yanit = hasta_yaniti(hasta, ss.mesajlar)
            except Exception as hata:
                ss.mesajlar.pop()  # cevap alınamayan mesajı geri al, öğrenci tekrar gönderebilsin
                st.error(hata_mesaji(hata))
                return
        if not yanit:
            ss.mesajlar.pop()
            st.warning("Danışan bu mesaja yanıt üretemedi. Soruyu biraz farklı ifade edip tekrar dene.")
            return
        st.markdown(yanit)
    ss.mesajlar.append({"rol": "hasta", "metin": yanit, "sesli": False, "saat": simdi()})
    kaydet()
    st.rerun()


if ss.bitis is not None:
    st.success(
        f"Görüşme tamamlandı ({sure_metni(ss.bitis - ss.baslangic)} dk). Katılımın için teşekkürler."
    )
    st.download_button(
        "📄 Görüşme dökümünü indir", data=dokum_metni(), file_name=dokum_dosya_adi(),
        mime="text/plain", type="primary",
    )
    if st.button("Yeni görüşme başlat"):
        gorusmeyi_sifirla()
        st.rerun()
    st.stop()

# Konuştukça mesaj kutusuna canlı yazan mikrofon (Chrome, Edge, Safari).
# Desteklemeyen tarayıcılarda aşağıdaki Gemini ses kaydı kullanılır.
with st.container(key="canli_mikrofon"):
    st.iframe(CANLI_MIKROFON, height=1)

# Sesli mesaj yazıya döküldüyse, gönderilmeden önce mesaj kutusuna yerleştir.
if ss.get("kutuya_yaz") is not None:
    ss["mesaj_kutusu"] = ss.pop("kutuya_yaz")
    ss["sesli_taslak"] = True

girdi = st.chat_input(
    "Mesajını yaz ya da 🎤 ile konuş...",
    key="mesaj_kutusu",
    accept_audio=True,
    submit_mode="disable",
)

if girdi:
    metin = (girdi.text or "").strip()
    ses = girdi.get("audio") if hasattr(girdi, "get") else None

    if ses is not None:
        ses_bayt = ses.getvalue()
        ozet = hashlib.md5(ses_bayt).hexdigest()
        if ozet != ss.son_ses:
            ss.son_ses = ozet
            with st.spinner("Konuşman yazıya dökülüyor..."):
                try:
                    dokum = sesi_yaziya_cevir(ses_bayt, ses.type)
                except Exception as hata:
                    st.error(hata_mesaji(hata))
                    st.stop()
            if not dokum:
                st.warning("Kayıtta anlaşılır bir konuşma bulunamadı. Tekrar dene.")
                st.stop()
            # Kutuda önceden yazılmış bir şey varsa konuşmayı onun sonuna ekle.
            ss.kutuya_yaz = f"{metin} {dokum}" if metin else dokum
            st.rerun()
    elif metin:
        mesaj_gonder(metin, sesli=ss.pop("sesli_taslak", False))
