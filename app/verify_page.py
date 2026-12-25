"""Public page behind the QR code of a report: https://global-proof.elcdt.com/verify/<reference>.

Shows whether the report is registered and valid, its key data, and lets the
reader check that a PDF is the exact document that was proofread (SHA-256 is
computed in the browser; the file is not uploaded).
"""
from html import escape

T = {
    "ar": dict(title="التحقق من تقرير التدقيق", valid="تقرير صالح ومسجّل", revoked="تم إلغاء هذا التقرير من قِبل مُصدِره", trial="تقرير تجريبي",
               missing="لا يوجد تقرير بهذا الرقم المرجعي", ref="الرقم المرجعي", doc="المستند", pages="الصفحات",
               words="الكلمات", reviewer="المدقق", date="تاريخ التقرير", score="درجة الجودة", result="النتيجة",
               passed="ناجح", failed="غير ناجح", issued="تاريخ التسجيل", check="التحقق من أن الملف هو نفسه الذي تم تدقيقه",
               choose="اختيار ملف PDF أو Word", same="مطابق: هذا هو الملف نفسه الذي تم تدقيقه", diff="غير مطابق: هذا الملف مختلف عن الملف الذي تم تدقيقه",
               note="لا يُرفع الملف؛ تتم المقارنة على الجهاز نفسه.", fp="البصمة (SHA-256)", method="طريقة الحساب",
               weights="الأوزان: حرج {critical} · كبير {major} · بسيط {minor} · محايد {neutral}",
               formula="الدرجة = 100 − (مجموع الأوزان × {per} ÷ عدد الكلمات) · حد النجاح {pass}"),
    "en": dict(title="Verify a proofreading report", valid="Valid, registered report", revoked="This report was cancelled by its issuer", trial="Test report",
               missing="No report exists with this reference", ref="Reference", doc="Document", pages="Pages",
               words="Words", reviewer="Reviewer", date="Report date", score="Quality score", result="Result",
               passed="Pass", failed="Does not pass", issued="Registered on", check="Check that a file is the one that was proofread",
               choose="Choose a PDF or Word file", same="Match: this is the exact file that was proofread", diff="No match: this file differs from the proofread file",
               note="The file is not uploaded; it is compared on your device.", fp="Fingerprint (SHA-256)", method="How the score was computed",
               weights="Weights: critical {critical} · major {major} · minor {minor} · neutral {neutral}",
               formula="Score = 100 − (sum of weights × {per} ÷ words) · pass from {pass}"),
    "tr": dict(title="Düzelti raporunu doğrulayın", valid="Geçerli, kayıtlı rapor", revoked="Bu rapor düzenleyeni tarafından iptal edildi", trial="Deneme raporu",
               missing="Bu referansla bir rapor bulunamadı", ref="Referans", doc="Belge", pages="Sayfa",
               words="Sözcük", reviewer="Düzeltmen", date="Rapor tarihi", score="Kalite puanı", result="Sonuç",
               passed="Geçti", failed="Geçmedi", issued="Kayıt tarihi", check="Bir dosyanın denetlenen dosya olduğunu doğrulayın",
               choose="PDF veya Word dosyası seçin", same="Eşleşiyor: denetlenen dosyanın aynısı", diff="Eşleşmiyor: bu dosya denetlenen dosyadan farklı",
               note="Dosya yüklenmez; karşılaştırma cihazınızda yapılır.", fp="Parmak izi (SHA-256)", method="Puanın hesaplanması",
               weights="Ağırlıklar: kritik {critical} · büyük {major} · küçük {minor} · nötr {neutral}",
               formula="Puan = 100 − (ağırlık toplamı × {per} ÷ sözcük sayısı) · geçme {pass}"),
}


def verify_html(reference: str, r: dict | None, lang: str, public_url: str) -> str:
    t = T.get(lang, T["ar"])
    d = "rtl" if lang == "ar" else "ltr"
    names = {"ar": "العربية", "en": "English", "tr": "Türkçe"}
    flag = lambda c: f'<img class="flag" src="/app/flags/{c}.svg" alt="" width="22" height="15">'
    items = "".join(f'<a href="?lang={code}" lang="{code}"{" class=on" if code == lang else ""}>{flag(code)}{name}</a>' for code, name in names.items())
    switch = (f'<details class="lng"><summary>'
              f'{flag(lang if lang in names else "ar")}<span>{names.get(lang, "العربية")}</span><i>▾</i></summary><div>{items}</div></details>')
    if not r:
        status_html = f'<div class="st bad">✕ {t["missing"]}</div>'
        body = f'<p class="muted">{t["ref"]}: <b dir="ltr">{escape(reference)}</b></p>'
    else:
        ok = not r["revoked"]
        status_html = (f'<div class="st ok">✓ {t["valid"]}</div>' if ok else f'<div class="st bad">✕ {t["revoked"]}</div>')
        if r.get("trial"):  # a test report (or one issued before numbering began): said plainly
            status_html += f'<div class="st bad">{t["trial"]}</div>'
        rows = [(t["ref"], f'<b dir="ltr">{escape(r["reference"])}</b>'), (t["doc"], f'<span dir="ltr">{escape(r["file_name"])}</span>'),
                (t["pages"], r["pages"]), (t["words"], r["words"]), (t["reviewer"], escape(r["reviewer_name"] or "—")),
                (t["date"], f'<span dir="ltr">{escape(r["report_date"])}</span>'),
                (t["issued"], f'<span dir="ltr">{escape(r["created_at"][:10])}</span>')]
        # the quality score is a suggested indicator for the reviewer only: not shown publicly
        body = "<table>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + "</table>"
        body += f"""<div class="box"><h2>{t["check"]}</h2>
<label class="btn">{t["choose"]}<input type="file" accept="application/pdf,.pdf,.docx,.doc" id="f" hidden></label>
<div id="res" class="res"></div><p class="muted small">{t["note"]}</p>
<p class="muted small">{t["fp"]}: <code dir="ltr">{escape(r["file_sha256"])}</code></p></div>
<script>
const expected = {r["file_sha256"]!r};
document.addEventListener('click', (e) => {{ document.querySelectorAll('details.lng[open]').forEach((d) => {{ if (!d.contains(e.target)) d.removeAttribute('open'); }}); }});
document.getElementById('f').addEventListener('change', async (e) => {{
  const f = e.target.files[0]; if (!f) return;
  const h = await crypto.subtle.digest('SHA-256', await f.arrayBuffer());
  const hex = [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('');
  const el = document.getElementById('res');
  el.className = 'res ' + (hex === expected ? 'ok' : 'bad');
  el.textContent = hex === expected ? {("✓ " + t["same"])!r} : {("✕ " + t["diff"])!r};
}});
</script>"""
    return f"""<!doctype html><html lang="{lang}" dir="{d}"><head><meta charset="utf-8"><link rel="stylesheet" href="/app/fonts/fonts.css">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{t["title"]} · Global-Proof</title>
<link rel="icon" href="/app/icon-32.png">
<style>
body{{margin:0;background:#EFE8F5;color:#14112B;font-family:Tajawal,"Segoe UI",Tahoma,system-ui,sans-serif;line-height:1.75}}
header{{background:linear-gradient(120deg,#1D0F29,#311B42 45%,#703E98);border-bottom:3px solid #E4F23A;color:#fff;padding:12px 16px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}}
header img{{width:34px;height:34px;border-radius:8px}} header b{{font-size:19px}} header .sw{{margin-inline-start:auto}}
.lng{{position:relative}} .lng summary{{list-style:none;cursor:pointer;display:flex;align-items:center;gap:6px;padding:7px 12px;border-radius:999px;background:rgba(255,255,255,.12);font-weight:700;font-size:14px;min-height:40px}}
.lng summary::-webkit-details-marker{{display:none}} .lng i{{font-style:normal;font-size:11px;opacity:.8}}
.lng>div{{position:absolute;inset-inline-end:0;top:calc(100% + 6px);background:#fff;border-radius:14px;box-shadow:0 14px 34px -12px rgba(20,17,43,.45);padding:6px;min-width:150px;z-index:5}}
.flag{{width:22px;height:15px;border-radius:3px;object-fit:cover;box-shadow:0 0 0 1px rgba(0,0,0,.15);flex-shrink:0;border-radius:3px}}
.lng>div a{{display:flex;gap:10px;color:#14112B;padding:8px 12px;border-radius:10px;font-size:15px;font-weight:500;min-height:auto}} .lng>div a.on{{background:#E4F23A;font-weight:700}} .lng>div a:hover{{background:#F3EDF8}}
header a{{color:#fff;text-decoration:none;font-size:15px;font-weight:700;padding:8px 14px;border-radius:999px;min-height:40px;display:inline-flex;align-items:center}} header a.on{{background:#E4F23A;color:#14112B}}
main{{max-width:640px;margin:24px auto;background:#fff;border:1.5px solid #B8A3CF;border-radius:18px;padding:24px;box-shadow:0 18px 40px -26px rgba(49,27,66,.4)}}
h1{{font-size:22px;margin:0 0 14px}} h2{{font-size:16px;margin:0 0 10px}}
.st{{padding:12px 16px;border-radius:12px;font-weight:bold;margin-bottom:16px}} .ok{{background:#E8F9D9;color:#1E6B12}} .bad{{background:#FDE2E3;color:#A1121A}}
table{{width:100%;border-collapse:collapse}} th,td{{text-align:start;padding:9px 6px;border-bottom:1px solid #EEE6F5;font-size:15px}} th{{color:#5E5368;font-weight:normal;width:40%}}
.box{{margin-top:22px;padding:16px;border-radius:14px;background:#F8F4FB;border:1.5px solid #B8A3CF}}
.btn{{display:inline-block;background:#E4F23A;color:#14112B;padding:10px 18px;border-radius:999px;font-weight:bold;cursor:pointer}}
.res{{margin-top:12px;padding:10px 14px;border-radius:10px;font-weight:bold}} .res:empty{{display:none}}
.muted{{color:#5E5368}} .small{{font-size:12px}} code{{word-break:break-all;font-size:11px}}
</style></head><body>
<header><img src="/app/icon-192.png" alt=""><b>Global-Proof</b><span class="sw">{switch}</span></header>
<main><h1>{t["title"]}</h1>{status_html}{body}</main></body></html>"""
