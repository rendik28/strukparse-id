"""Horoskop harian 12 zodiak berbahasa Indonesia (konten original).

Semua teks ditulis sendiri untuk produk ini — tidak disalin dari situs
horoskop mana pun. Setiap zodiak punya 7 varian teks "umum" dan 3 teks
pendek untuk tiap kategori karier / cinta / keuangan. Pemilihan
deterministik berdasarkan tanggal: tanggal yang sama selalu menghasilkan
teks yang sama; tanggal berbeda mengganti teks (diputar lewat hash MD5
dari tanggal + nama zodiak).

Hanya untuk hiburan — bukan nasihat medis, keuangan, atau keputusan hidup.
"""

import hashlib
from datetime import date

# (nama Indonesia, nama Inggris, elemen, awal, akhir)
# Rentang tanggal (bulan, hari) inklusif.
SIGNS = [
    ("Aries", "Aries", "Api", (3, 21), (4, 19)),
    ("Taurus", "Taurus", "Tanah", (4, 20), (5, 20)),
    ("Gemini", "Gemini", "Udara", (5, 21), (6, 20)),
    ("Kanker", "Cancer", "Air", (6, 21), (7, 22)),
    ("Leo", "Leo", "Api", (7, 23), (8, 22)),
    ("Virgo", "Virgo", "Tanah", (8, 23), (9, 22)),
    ("Libra", "Libra", "Udara", (9, 23), (10, 22)),
    ("Skorpio", "Scorpio", "Air", (10, 23), (11, 21)),
    ("Sagitarius", "Sagittarius", "Api", (11, 22), (12, 21)),
    ("Kaprikornus", "Capricorn", "Tanah", (12, 22), (1, 19)),
    ("Akuarius", "Aquarius", "Udara", (1, 20), (2, 18)),
    ("Pises", "Pisces", "Air", (2, 19), (3, 20)),
]

ALIASES = {
    "aries": "Aries", "taurus": "Taurus", "gemini": "Gemini",
    "kanker": "Kanker", "cancer": "Kanker",
    "leo": "Leo", "virgo": "Virgo", "libra": "Libra",
    "skorpio": "Skorpio", "scorpio": "Skorpio",
    "sagitarius": "Sagitarius", "sagittarius": "Sagitarius",
    "kaprikornus": "Kaprikornus", "capricorn": "Kaprikornus",
    "akuarius": "Akuarius", "aquarius": "Akuarius",
    "pises": "Pises", "pisces": "Pises",
}

MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
             "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _range_str(start, end):
    return "%d %s - %d %s" % (start[1], MONTHS_ID[start[0] - 1],
                              end[1], MONTHS_ID[end[0] - 1])


def sign_from_birthday(day):
    """Zodiak dari tanggal lahir (datetime.date)."""
    md = (day.month, day.day)
    for name, _en, _el, start, end in SIGNS:
        if start <= end:
            if start <= md <= end:
                return name
        else:  # rentang melewati pergantian tahun (Kaprikornus)
            if md >= start or md <= end:
                return name
    return None


def _pick(texts, day, sign, salt):
    h = hashlib.md5(("%s|%s|%s" % (day.isoformat(), sign, salt)
                     ).encode("utf-8")).hexdigest()
    return texts[int(h[:8], 16) % len(texts)]


# ---------------------------------------------------------------- teks
# Format per zodiak: {"umum": [7 teks], "karier": [3], "cinta": [3],
#                     "keuangan": [3]}
TEXTS = {
"Aries": {
"umum": [
 "Energimu sedang penuh hari ini. Salurkan ke satu hal yang sudah lama tertunda, bukan ke sepuluh hal sekaligus.",
 "Hari ini cocok untuk memulai, bukan untuk menunggu. Satu langkah kecil lebih baik daripada rencana yang sempurna.",
 "Kesabaranmu diuji hari ini. Tarik napas sebelum menjawab, dan kamu akan terhindar dari perdebatan yang tidak perlu.",
 "Ada kabar baik dari arah yang tidak kamu duga. Tetap buka mata dan jangan tolak bantuan yang ditawarkan.",
 "Fokusmu tajam hari ini. Manfaatkan untuk menyelesaikan pekerjaan yang butuh konsentrasi penuh.",
 "Hari ini ajak dirimu bergerak — olahraga ringan atau jalan sore bisa mengubah suasana hatimu sepenuhnya.",
 "Keberanianmu dibutuhkan seseorang di sekitarmu hari ini. Jangan ragu menyuarakan pendapatmu.",
],
"karier": [
 "Idemu di rapat hari ini punya peluang didengar — sampaikan dengan singkat dan jelas.",
 "Tugas yang menumpuk sebaiknya diurutkan dari yang paling berdampak, bukan yang paling mudah.",
 "Atasan sedang memperhatikan caramu menyelesaikan masalah. Tunjukkan hasil, bukan janji.",
],
"cinta": [
 "Jujur soal perasaanmu hari ini, pasanganmu justru menghargai keterbukaan itu.",
 "Kalau masih sendiri, percakapan santai dengan orang baru bisa berkembang jadi sesuatu.",
 "Luangkan waktu berkualitas berdua tanpa gawai — hal kecil itu besar artinya.",
],
"keuangan": [
 "Tahan dulu pembelian yang sifatnya keinginan, bukan kebutuhan.",
 "Ada pemasukan kecil tak terduga; simpan dulu sebelum dibelanjakan.",
 "Cek langganan bulananmu — mungkin ada yang sudah tidak terpakai.",
],
},
"Taurus": {
"umum": [
 "Hari ini nikmati hal-hal sederhana: makanan enak, udara pagi, dan pekerjaan yang selesai tepat waktu.",
 "Keteguhanmu adalah kekuatanmu. Jangan biarkan komentar orang mengubah rencanamu.",
 "Sesuatu yang kamu rawat dengan sabar mulai menunjukkan hasil. Terus lanjutkan.",
 "Hari ini bagus untuk merapikan: meja kerja, keuangan, atau pikiran yang berantakan.",
 "Jangan terburu-buru mengambil keputusan besar hari ini. Tidur dulu, jawab besok.",
 "Tubuhmu minta istirahat. Dengarkan sebelum ia memaksa.",
 "Ada orang yang diam-diam mengagumi caramu bekerja. Tetap konsisten.",
],
"karier": [
 "Rutinitasmu hari ini berjalan mulus — gunakan waktu luangnya untuk merapikan rencana minggu depan.",
 "Negosiasi soal gaji atau proyek sebaiknya dilakukan dengan data, bukan perasaan.",
 "Rekan kerja butuh ketelitianmu. Bantuan kecil darimu bisa menyelamatkan tenggat mereka.",
],
"cinta": [
 "Kestabilanmu membuat pasangan merasa aman. Ungkapkan apresiasi dengan tindakan kecil.",
 "Kalau masih sendiri, seseorang yang sabar dan tenang sedang mendekat.",
 "Jangan pendam kecewa — bicarakan dengan tenang sebelum jadi besar.",
],
"keuangan": [
 "Hari baik untuk menabung, bukan belanja. Sisihkan dulu di awal.",
 "Hindari pinjaman untuk gaya hidup. Tunggu sampai benar-benar perlu.",
 "Harga yang kamu incar mungkin turun minggu depan — bersabarlah.",
],
},
"Gemini": {
"umum": [
 "Pikiranmu lincah hari ini. Cocok untuk menulis, berdiskusi, atau belajar hal baru.",
 "Dua pilihan di depanmu sama menariknya. Pilih yang membuatmu penasaran, bukan yang paling aman.",
 "Percakapan tak terduga hari ini bisa membuka pintu baru. Jangan buru-buru mengakhiri obrolan.",
 "Fokusmu mudah terpecah. Kerjakan dalam blok waktu pendek dengan jeda di antaranya.",
 "Kabar dari teman lama datang hari ini. Balas pesannya — ada hal menyenangkan di baliknya.",
 "Rasa ingin tahumu adalah modal. Ikuti satu topik sampai tuntas hari ini.",
 "Hari ini kata-katamu berpengaruh. Gunakan untuk menenangkan, bukan memanaskan.",
],
"karier": [
 "Presentasimu akan lebih kuat kalau disertai satu contoh nyata, bukan sekadar teori.",
 "Jangan ambil dua proyek besar sekaligus. Selesaikan satu, baru lanjut.",
 "Networking santai hari ini — kopi dengan rekan lama bisa jadi peluang.",
],
"cinta": [
 "Obrolan ringan hari ini justru memperdalam hubunganmu dengan pasangan.",
 "Kalau masih sendiri, daya tarikmu ada pada caramu bercerita. Jangan disembunyikan.",
 "Hindari salah paham lewat chat — telepon langsung lebih jelas.",
],
"keuangan": [
 "Jangan tergoda promo kilat. Bandingkan harga dulu sebelum checkout.",
 "Pengeluaran kecil yang sering justru yang paling menguras. Catat seminggu ini.",
 "Ada peluang penghasilan sampingan dari keahlian komunikasimu.",
],
},
"Kanker": {
"umum": [
 "Perasaanmu peka hari ini — itu kelebihan, bukan kelemahan. Percayai intuisimu.",
 "Rumah dan keluarga butuh perhatianmu. Satu panggilan telepon bisa memperbaiki banyak hal.",
 "Jangan simpan semuanya sendiri. Ceritakan ke orang yang kamu percaya.",
 "Hari ini cocok untuk menyelesaikan urusan rumah yang tertunda.",
 "Emosimu naik turun; beri dirimu ruang sebelum merespons hal penting.",
 "Seseorang dari masa lalu muncul lagi. Dengarkan dulu, putuskan belakangan.",
 "Kebaikan kecil yang kamu lakukan hari ini kembali padamu lebih cepat dari dugaan.",
],
"karier": [
 "Suasana kerja membaik kalau kamu yang memulai sapaan hangat. Coba hari ini.",
 "Jangan bawa perasaan ke rapat — pisahkan fakta dari emosi, hasilnya lebih dihargai.",
 "Atasan menghargai caramu menjaga tim. Teruskan.",
],
"cinta": [
 "Pasanganmu butuh didengar, bukan dinasihati. Dengarkan sampai selesai.",
 "Kalau masih sendiri, orang yang perhatian dan tulus sedang memperhatikanmu.",
 "Masak bersama atau makan malam di rumah bisa jadi momen terbaik hari ini.",
],
"keuangan": [
 "Prioritaskan kebutuhan rumah tangga sebelum yang lain minggu ini.",
 "Tabungan daruratmu jangan disentuh untuk hal yang bisa ditunda.",
 "Ada pengeluaran keluarga tak terduga — siapkan cadangan kecil.",
],
},
"Leo": {
"umum": [
 "Sorotan hari ini mengarah padamu. Tampil dengan percaya diri, tapi tetap rendah hati.",
 "Ide besarmu butuh panggung. Sampaikan, dan biarkan orang lain ikut bersemangat.",
 "Hari ini pujian datang dari arah tak terduga. Terima dengan lapang.",
 "Jangan biarkan ego menghalangi kerja sama. Kemenangan bersama lebih manis.",
 "Energi kreatifmu sedang tinggi. Tuangkan ke proyek yang kamu cintai.",
 "Ada yang butuh semangatmu hari ini. Satu kalimat darimu bisa mengubah harinya.",
 "Rayakan pencapaian kecilmu hari ini — kamu sudah bekerja keras.",
],
"karier": [
 "Pimpin rapat dengan tegas tapi hangat. Tim akan mengikutimu.",
 "Jangan ragu meminta pengakuan atas hasil kerjamu — itu hakmu.",
 "Proyek yang kamu pimpin masuk fase penting. Perhatikan detailnya.",
],
"cinta": [
 "Pasanganmu ingin diperhatikan. Kejutan kecil hari ini sangat berarti.",
 "Kalau masih sendiri, kepercayaan dirimu adalah daya tarik terkuatmu.",
 "Jangan biarkan gengsi menghalangi permintaan maaf yang seharusnya.",
],
"keuangan": [
 "Tahan keinginan tampil mewah minggu ini — tabunganmu akan berterima kasih.",
 "Investasi pada penampilan boleh, asal tidak mengorbankan kebutuhan pokok.",
 "Pemasukan tambahan mungkin datang dari proyek kreatifmu.",
],
},
"Virgo": {
"umum": [
 "Ketelitianmu hari ini menyelamatkan banyak hal. Periksa sekali lagi sebelum mengirim.",
 "Hari yang baik untuk merapikan rencana dan menyusun ulang prioritas.",
 "Jangan terlalu keras pada dirimu sendiri. Yang selesai 80% tetap sebuah kemajuan.",
 "Seseorang menghargai bantuanmu yang selama ini tak terucap. Teruslah membantu.",
 "Kesehatanmu butuh perhatian: minum cukup, tidur cukup, jalan sebentar.",
 "Detail kecil yang kamu tangkap hari ini mencegah masalah besar minggu depan.",
 "Lepaskan satu hal yang di luar kendalimu. Fokus pada yang bisa kamu ubah.",
],
"karier": [
 "Dokumentasi dan kerapian kerjamu sedang dinilai — kamu sudah di jalur yang benar.",
 "Jangan terima semua tugas sekaligus. Pilih yang sesuai prioritas tim.",
 "Saran perbaikanmu hari ini didengar, asal disampaikan dengan cara yang membangun.",
],
"cinta": [
 "Pasanganmu menghargai perhatianmu pada hal-hal kecil. Lanjutkan.",
 "Kalau masih sendiri, ketulusanmu lebih menarik daripada kesempurnaan.",
 "Jangan menganalisis berlebihan — kadang cinta hanya butuh dirasakan.",
],
"keuangan": [
 "Buat anggaran sederhana minggu ini dan patuhi — hasilnya terasa bulan depan.",
 "Hindari belanja impulsif saat stres. Ganti dengan jalan kaki sebentar.",
 "Cek tagihan yang jatuh tempo hari ini agar tidak kena denda.",
],
},
"Libra": {
"umum": [
 "Keseimbanganmu hari ini diuji. Pilih jalan tengah, tapi jangan sampai tidak memilih sama sekali.",
 "Keindahan dan ketertiban memberimu energi. Rapikan satu sudut rumahmu.",
 "Hari ini cocok untuk mendamaikan dua pihak yang berselisih — kamu penengah yang baik.",
 "Keputusan yang tertunda sebaiknya diputuskan hari ini. Data sudah cukup.",
 "Luangkan waktu untuk dirimu sendiri tanpa merasa bersalah.",
 "Seseorang membutuhkan kejujuranmu yang lembut. Sampaikan dengan cara yang baik.",
 "Seni, musik, atau sekadar pemandangan bagus bisa memperbaiki harimu.",
],
"karier": [
 "Kolaborasi hari ini berjalan lancar kalau kamu yang menjembatani perbedaan pendapat.",
 "Jangan tunda keputusan penting — tim menunggumu.",
 "Presentasi dengan visual yang rapi akan lebih meyakinkan.",
],
"cinta": [
 "Pasanganmu merindukan perhatian yang seimbang — beri dan terima sama besarnya.",
 "Kalau masih sendiri, seseorang yang anggun dan tenang menarik perhatianmu.",
 "Kencan sederhana dengan percakapan jujur lebih bermakna daripada yang mewah.",
],
"keuangan": [
 "Seimbangkan pemasukan dan pengeluaran minggu ini — satu pengeluaran mewah boleh, dua jangan.",
 "Tawaran kerja sama finansial perlu dibaca detailnya sebelum disetujui.",
 "Jangan pinjamkan uang yang kamu sendiri masih butuhkan.",
],
},
"Skorpio": {
"umum": [
 "Intuisimu sangat tajam hari ini. Kalau ada yang terasa janggal, percayai perasaan itu.",
 "Rahasia yang kamu simpan akhirnya bisa dilepaskan — dengan cara yang aman.",
 "Fokusmu dalam hari ini luar biasa. Kerjakan hal tersulit di pagi hari.",
 "Jangan biarkan masa lalu mengatur harimu. Satu langkah maju sudah cukup.",
 "Seseorang sedang mengujimu. Tetap tenang, dan jawab dengan tindakan.",
 "Transformasi kecil dimulai hari ini: satu kebiasaan baru, satu hal yang ditinggalkan.",
 "Kekuatanmu ada pada ketekunan. Orang lain mungkin berhenti, kamu tidak.",
],
"karier": [
 "Riset atau investigasi kecil hari ini mengungkap fakta penting. Gali lebih dalam.",
 "Jangan bagikan rencanamu ke semua orang — simpan untuk yang terpercaya.",
 "Tugas rahasia atau sensitif sebaiknya kamu yang pegang. Kamu bisa dipercaya.",
],
"cinta": [
 "Kedalaman perasaanmu adalah hadiah, bukan beban — pasangan yang tepat memahaminya.",
 "Kalau masih sendiri, ketertarikan yang dalam sedang tumbuh dari percakapan jujur.",
 "Cemburu wajar, tapi jangan biarkan mengendalikanmu. Bicarakan baik-baik.",
],
"keuangan": [
 "Rencana keuangan jangka panjangmu sedang di jalur yang benar. Jangan diganggu emosi sesaat.",
 "Waspada penawaran yang terlalu bagus untuk jadi kenyataan.",
 "Sisihkan untuk dana darurat sebelum yang lain.",
],
},
"Sagitarius": {
"umum": [
 "Petualangan kecil hari ini menyegarkan pikiranmu. Coba rute baru pulang kerja.",
 "Optimismemu menular. Orang di sekitarmu ikut bersemangat karenamu.",
 "Rencana perjalanan atau belajar hal baru sebaiknya mulai disusun hari ini.",
 "Jangan janji terlalu banyak. Satu janji yang ditepati lebih berharga.",
 "Hari ini keberuntungan berpihak pada yang berani mencoba.",
 "Humormu mencairkan suasana tegang. Gunakan dengan bijak.",
 "Kebebasanmu penting, tapi jangan lupa tanggung jawab yang menunggu.",
],
"karier": [
 "Ide besarmu butuh langkah pertama yang kecil. Ambil hari ini.",
 "Jangan takut mengajukan diri untuk proyek yang menantang — kamu siap.",
 "Atasan menghargai kejujuranmu. Terus terang soal tenggat yang tidak realistis.",
],
"cinta": [
 "Pasanganmu ingin ikut petualanganmu — ajak, jangan jalan sendiri.",
 "Kalau masih sendiri, seseorang yang spontan dan jujur sedang mendekat.",
 "Beri ruang satu sama lain; rindu tumbuh dari jarak yang sehat.",
],
"keuangan": [
 "Anggaran perjalanan sebaiknya disiapkan dari sekarang, sedikit demi sedikit.",
 "Hindari taruhan atau spekulasi hari ini — keberuntunganmu bukan di sana.",
 "Pengeluaran untuk belajar adalah investasi, bukan pemborosan.",
],
},
"Kaprikornus": {
"umum": [
 "Kerja kerasmu mulai terlihat hasilnya. Jangan berhenti di tengah jalan.",
 "Hari ini disiplinmu adalah keunggulan. Susun daftar dan coret satu per satu.",
 "Seseorang yang lebih muda butuh bimbinganmu. Luangkan waktu sebentar.",
 "Jangan abaikan kesehatan demi tenggat. Istirahat adalah bagian dari rencana.",
 "Keputusan finansial besar sebaiknya dipikirkan sekali lagi sebelum ditandatangani.",
 "Reputasimu dibangun dari konsistensi. Hari ini buktikannya lagi.",
 "Luangkan waktu untuk keluarga — mereka merindukanmu lebih dari yang kamu kira.",
],
"karier": [
 "Rencana jangka panjangmu mendapat dukungan. Sampaikan ke atasan hari ini.",
 "Jangan ragu menolak tugas yang di luar kapasitasmu — itu profesional.",
 "Promosi atau pengakuan sedang mendekat. Pastikan hasil kerjamu terlihat.",
],
"cinta": [
 "Kesetiaanmu adalah bahasa cintamu. Tunjukkan lewat kehadiran, bukan kata-kata.",
 "Kalau masih sendiri, seseorang yang serius dan stabil sedang memperhatikanmu.",
 "Jangan terlalu sibuk bekerja sampai lupa merayakan hubunganmu.",
],
"keuangan": [
 "Hari yang baik untuk meninjau investasi atau tabungan jangka panjangmu.",
 "Tahan belanja besar sampai kamu yakin dananya memang tersedia.",
 "Catat pengeluaran minggu ini — polanya akan mengejutkanmu.",
],
},
"Akuarius": {
"umum": [
 "Idemu yang tidak biasa hari ini justru yang paling dibutuhkan. Sampaikan.",
 "Hari ini cocok untuk mencoba cara baru menyelesaikan masalah lama.",
 "Temanmu butuh sudut pandangmu yang berbeda. Jangan simpan sendiri.",
 "Jangan ikuti arus hanya karena semua orang melakukannya. Kamu punya alasan.",
 "Teknologi atau alat baru bisa mempermudah harimu. Coba satu hal baru.",
 "Luangkan waktu untuk komunitasmu — kontribusimu berarti.",
 "Pikiranmu melayang ke masa depan. Catat ide-ide itu sebelum hilang.",
],
"karier": [
 "Usulan inovasimu hari ini berpeluang diterima — siapkan data pendukungnya.",
 "Kerja mandiri lebih produktif hari ini daripada rapat beruntun.",
 "Kolaborasi dengan orang dari bidang lain bisa membuka peluang baru.",
],
"cinta": [
 "Pasanganmu menghargai kebebasan berpikir yang kamu berikan. Balas dengan hal yang sama.",
 "Kalau masih sendiri, ketertarikan tumbuh dari percakapan yang tidak biasa.",
 "Jangan takut terlihat aneh — keunikanmu justru yang dicari.",
],
"keuangan": [
 "Pengeluaran untuk teknologi yang menunjang kerja adalah investasi yang wajar.",
 "Jangan ikuti tren investasi hanya karena ramai. Pahami dulu.",
 "Sisihkan dana untuk proyek pribadimu — ide besarmu butuh modal.",
],
},
"Pises": {
"umum": [
 "Imajinasimu sedang subur hari ini. Tuangkan ke tulisan, gambar, atau musik.",
 "Empatimu kuat — tapi jaga batas agar tidak ikut tenggelam dalam masalah orang lain.",
 "Hari ini dengarkan kata hatimu sebelum kata orang lain.",
 "Mimpi semalam mungkin menyimpan pesan. Catat sebelum terlupa.",
 "Air dan ketenangan membantumu berpikir jernih. Jalan di tepi air bila bisa.",
 "Seseorang butuh kebaikanmu hari ini. Satu tindakan kecil sangat berarti.",
 "Jangan lari dari kenyataan — hadapi satu hal kecil dulu, sisanya menyusul.",
],
"karier": [
 "Kreativitasmu hari ini menyelesaikan masalah yang logika saja tidak bisa.",
 "Jangan biarkan tenggat merusak kualitas karyamu — minta waktu bila perlu.",
 "Rekan kerja menghargai kelembutan caramu menyampaikan kritik.",
],
"cinta": [
 "Romantisme kecil hari ini — pesan manis atau lagu favorit — sangat berarti bagi pasanganmu.",
 "Kalau masih sendiri, seseorang yang peka dan tulus sedang mendekatimu.",
 "Jangan idealisasi seseorang; lihat dia apa adanya, dan cintai itu.",
],
"keuangan": [
 "Jangan belanja saat sedang emosional. Tunggu sampai pikiran jernih.",
 "Bantuan keuangan untuk orang lain boleh, asal tidak mengorbankan kebutuhanmu.",
 "Catat pemasukan kecil yang sering terlupa — jumlahnya lumayan.",
],
},
}


def get_horoscope(sign=None, birthday=None, day=None):
    """Horoskop harian. sign = nama zodiak (ID/EN), birthday = tanggal lahir
    (datetime.date) bila sign tidak diisi, day = tanggal horoskop
    (default hari ini). Kembalikan (status, payload_dict)."""
    if day is None:
        day = date.today()
    name = None
    if sign:
        name = ALIASES.get(sign.strip().lower())
        if not name:
            return 400, {
                "error": "zodiak tidak dikenal: %s" % sign,
                "zodiak_didukung": [s[0] for s in SIGNS],
            }
    elif birthday is not None:
        name = sign_from_birthday(birthday)
    else:
        return 400, {
            "error": "isi ?zodiak=nama atau ?tanggal=YYYY-MM-DD (tanggal lahir)",
            "zodiak_didukung": [s[0] for s in SIGNS],
        }
    info = next(s for s in SIGNS if s[0] == name)
    texts = TEXTS[name]
    lucky = int(hashlib.md5(("%s|%s|lucky" % (day.isoformat(), name)
                              ).encode("utf-8")).hexdigest()[:4], 16) % 99 + 1
    return 200, {
        "zodiak": name,
        "zodiak_en": info[1],
        "elemen": info[2],
        "rentang": _range_str(info[3], info[4]),
        "tanggal": day.isoformat(),
        "horoskop": {
            "umum": _pick(texts["umum"], day, name, "umum"),
            "karier": _pick(texts["karier"], day, name, "karier"),
            "cinta": _pick(texts["cinta"], day, name, "cinta"),
            "keuangan": _pick(texts["keuangan"], day, name, "keuangan"),
        },
        "angka_keberuntungan": lucky,
        "catatan": "Hanya untuk hiburan — bukan nasihat medis, keuangan, "
                   "atau keputusan hidup.",
    }


def supported_signs():
    return [s[0] for s in SIGNS]
