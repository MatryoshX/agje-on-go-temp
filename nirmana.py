#!/usr/bin/env python3
"""
Generator nirmana dari karakter Jepang (1024x1024).

Mode:
  eye     Mata dari karakter (tanpa alis) + ornamen di luar mata
  vortex  Pusaran spiral dengan kesan masuk ke dalam (tunnel)

Karakter: hiragana 46 + katakana 46 + kanji joyo (2136) + jinmeiyo (862).

Contoh:
    pip install pillow numpy
    python nirmana.py eye --palette japan --seed 5 --circle
    python nirmana.py vortex --arms 9 --seed 2 --circle
    python nirmana.py --help
"""
import argparse
import glob
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = 1024
CX = CY = S / 2
RED = (188, 0, 45)  # #BC002D, merah bendera Jepang

HIRAGANA = list("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん")
KATAKANA = list("アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン")
assert len(HIRAGANA) == 46 and len(KATAKANA) == 46

# Kanji joyo (2136) dan jinmeiyo (862), sumber: KANJIDIC2 (grade 1-6, 8 / 9, 10)
JOYO = "一丁七万丈三上下不与且世丘丙両並中串丸丹主丼久乏乗乙九乞乱乳乾亀了予争事二互五井亜亡交享京亭人仁今介仏仕他付仙代令以仮仰仲件任企伎伏伐休会伝伯伴伸伺似但位低住佐体何余作佳併使例侍供依価侮侯侵侶便係促俊俗保信修俳俵俸俺倉個倍倒候借倣値倫倹偉偏停健側偵偶偽傍傑傘備催傲債傷傾僅働像僕僚僧儀億儒償優元兄充兆先光克免児党入全八公六共兵具典兼内円冊再冒冗写冠冥冬冶冷凄准凍凝凡処凶凸凹出刀刃分切刈刊刑列初判別利到制刷券刹刺刻則削前剖剛剣剤剥副剰割創劇力功加劣助努励労効劾勃勅勇勉動勘務勝募勢勤勧勲勾匂包化北匠匹区医匿十千升午半卑卒卓協南単博占印危即却卵卸厄厘厚原厳去参又及友双反収叔取受叙口古句叫召可台叱史右号司各合吉同名后吏吐向君吟否含吸吹呂呈呉告周呪味呼命和咲咽哀品員哲哺唄唆唇唐唯唱唾商問啓善喉喚喜喝喩喪喫営嗅嗣嘆嘱嘲器噴嚇囚四回因団困囲図固国圏園土圧在地坂均坊坑坪垂型垣埋城域執培基埼堀堂堅堆堕堤堪報場塀塁塊塑塔塗塚塞塡塩塾境墓増墜墨墳墾壁壇壊壌士壮声壱売変夏夕外多夜夢大天太夫央失奇奈奉奏契奔奥奨奪奮女奴好如妃妄妊妖妙妥妨妬妹妻姉始姓委姫姻姿威娘娠娯婆婚婦婿媒媛嫁嫉嫌嫡嬢子孔字存孝季孤学孫宅宇守安完宗官宙定宛宜宝実客宣室宮宰害宴宵家容宿寂寄密富寒寛寝察寡寧審寮寸寺対寿封専射将尉尊尋導小少尚就尺尻尼尽尾尿局居屈届屋展属層履屯山岐岡岩岬岳岸峠峡峰島崇崎崖崩嵐川州巡巣工左巧巨差己巻巾市布帆希帝帥師席帯帰帳常帽幅幕幣干平年幸幹幻幼幽幾庁広床序底店府度座庫庭庶康庸廃廉廊延廷建弁弄弊式弐弓弔引弟弥弦弧弱張強弾当彙形彩彫彰影役彼往征径待律後徐徒従得御復循微徳徴徹心必忌忍志忘忙応忠快念怒怖思怠急性怨怪恋恐恒恣恥恨恩恭息恵悔悟悠患悦悩悪悲悼情惑惜惧惨惰想愁愉意愚愛感慄慈態慌慎慕慢慣慨慮慰慶憂憎憤憧憩憬憲憶憾懇懐懲懸成我戒戚戦戯戴戸戻房所扇扉手才打払扱扶批承技抄把抑投抗折抜択披抱抵抹押抽担拉拍拐拒拓拘拙招拝拠拡括拭拳拶拷拾持指挑挙挟挨挫振挿捉捕捗捜捨据捻掃授掌排掘掛採探接控推措掲描提揚換握揮援揺損搬搭携搾摂摘摩摯撃撤撮撲擁操擦擬支改攻放政故敏救敗教敢散敬数整敵敷文斉斎斑斗料斜斤斥斬断新方施旅旋族旗既日旦旧旨早旬旺昆昇明易昔星映春昧昨昭是昼時晩普景晴晶暁暇暑暖暗暦暫暮暴曇曖曜曲更書曹曽替最月有服朕朗望朝期木未末本札朱朴机朽杉材村束条来杯東松板析枕林枚果枝枠枢枯架柄某染柔柱柳柵査柿栃栄栓校株核根格栽桁桃案桑桜桟梅梗梨械棄棋棒棚棟森棺椅植椎検業極楷楼楽概構様槽標模権横樹橋機欄欠次欧欲欺款歌歓止正武歩歯歳歴死殉殊残殖殴段殺殻殿毀母毎毒比毛氏民気水氷永氾汁求汎汗汚江池汰決汽沃沈沖沙没沢河沸油治沼沿況泉泊泌法泡波泣泥注泰泳洋洗洞津洪活派流浄浅浜浦浪浮浴海浸消涙涯液涼淑淡淫深混添清渇済渉渋渓減渡渦温測港湖湧湯湾湿満源準溝溶溺滅滋滑滝滞滴漁漂漆漏演漠漢漫漬漸潔潜潟潤潮潰澄激濁濃濫濯瀬火灯灰災炉炊炎炭点為烈無焦然焼煎煙照煩煮熊熟熱燃燥爆爪爵父爽片版牙牛牧物牲特犠犬犯状狂狙狩独狭猛猟猫献猶猿獄獣獲玄率玉王玩珍珠班現球理琴瑠璃璧環璽瓦瓶甘甚生産用田由甲申男町画界畏畑畔留畜畝略番異畳畿疎疑疫疲疾病症痕痘痛痢痩痴瘍療癒癖発登白百的皆皇皮皿盆益盗盛盟監盤目盲直相盾省眉看県真眠眺眼着睡督睦瞬瞭瞳矛矢知短矯石砂研砕砲破硝硫硬碁碑確磁磨礁礎示礼社祈祉祖祝神祥票祭禁禅禍福秀私秋科秒秘租秩称移程税稚種稲稼稽稿穀穂積穏穫穴究空突窃窒窓窟窮窯立竜章童端競竹笑笛符第筆等筋筒答策箇箋算管箱箸節範築篤簡簿籍籠米粉粋粒粗粘粛粧精糖糧糸系糾紀約紅紋納純紙級紛素紡索紫累細紳紹紺終組経結絞絡給統絵絶絹継続維綱網綻綿緊総緑緒線締編緩緯練緻縁縄縛縦縫縮績繁繊織繕繭繰缶罪置罰署罵罷羅羊美羞群羨義羽翁翌習翻翼老考者耐耕耗耳聖聞聴職肉肌肖肘肝股肢肥肩肪肯育肺胃胆背胎胞胴胸能脂脅脇脈脊脚脱脳腎腐腕腫腰腸腹腺膚膜膝膨膳臆臓臣臨自臭至致臼興舌舎舗舞舟航般舶舷船艇艦良色艶芋芝芯花芳芸芽苗苛若苦英茂茎茨茶草荒荘荷菊菌菓菜華萎落葉著葛葬蒸蓄蓋蔑蔵蔽薄薦薪薫薬藍藤藩藻虎虐虚虜虞虫虹蚊蚕蛇蛍蛮蜂蜜融血衆行術街衛衝衡衣表衰衷袋袖被裁裂装裏裕補裸製裾複褐褒襟襲西要覆覇見規視覚覧親観角解触言訂訃計討訓託記訟訪設許訳訴診証詐詔評詞詠詣試詩詮詰話該詳誇誉誌認誓誕誘語誠誤説読誰課調談請論諦諧諭諮諸諾謀謁謄謎謙講謝謡謹識譜警議譲護谷豆豊豚象豪貌貝貞負財貢貧貨販貪貫責貯貴買貸費貼貿賀賂賃賄資賊賓賛賜賞賠賢賦質賭購贈赤赦走赴起超越趣足距跡路跳践踊踏踪蹴躍身車軌軍軒軟転軸軽較載輝輩輪輸轄辛辞辣辱農辺込迅迎近返迫迭述迷追退送逃逆透逐逓途通逝速造連逮週進逸遂遅遇遊運遍過道達違遜遠遡遣適遭遮遵遷選遺避還那邦邪邸郊郎郡部郭郵郷都酌配酎酒酔酢酪酬酵酷酸醒醜醸采釈里重野量金釜針釣鈍鈴鉄鉛鉢鉱銀銃銅銘銭鋭鋳鋼錠錦錬錮錯録鍋鍛鍵鎌鎖鎮鏡鐘鑑長門閉開閑間関閣閥閲闇闘阜阪防阻附降限陛院陣除陥陪陰陳陵陶陸険陽隅隆隊階随隔隙際障隠隣隷隻雄雅集雇雌雑離難雨雪雰雲零雷電需震霊霜霧露青静非面革靴韓音韻響頂頃項順須預頑頒頓領頭頰頻頼題額顎顔顕願類顧風飛食飢飯飲飼飽飾餅養餌餓館首香馬駄駅駆駐駒騎騒験騰驚骨骸髄高髪鬱鬼魂魅魔魚鮮鯨鳥鳴鶏鶴鹿麓麗麦麺麻黄黒黙鼓鼻齢"
JINMEI = "丑丞乃之乎乘也云亘亙些亞亥亦亨亮仔伊伍伶伽佃佑佛侃來侑俄俐俠俣俱倖倦倭偲傭傳僞價儉儲允兎兒兜其冨冴凉凌凛凜凧凪凰凱函剩劉劍劫勁勳勺勿匁匡卜卯卷卽卿厨厩叉叡叢只叶吞吻吾哉哨哩啄喋喧喬單喰嘉嘗嘩噂噌嚴圃圈國圓團圭坐坦埜埴堯堰堵堺塙增壕壘壞壬壯壽夷奄奎套奧奬姥姪娃娩嬉孃孜孟宋宏宕宥寅寓寢實寬寵將專尖尤尭屑峨峯峻峽崚嵩嵯嶋嶺巌巖巢巫已巳巴巷巽帖帶幌幡庄庇庚庵廟廣廳廻廿弘弛彈彌彗彦彪彬從徠徵德徽忽怜恆恕恢恰悉悌惇惚惟惠惡惣惹惺愼慧憐應懷戊或戟戰戲托拂拔拜按挺挽捧捲捷捺掠掬揃揭搖搜摑摺撒撞撫播撰擊擢攝收敍敦斐斡斧斯於旭昂昊昌昏昴晃晄晋晏晒晚晝晟晦晨智暉暢曆曉曙曝曳曾朋朔李杏杖杜杭杵杷枇柊柏柑柘柚柴柾栖栗栞桂桐桔桧桶梁梓梛條梢梧梯梶棲椀椋椛椰椿楊楓楕楚楠楢楯榊榎榛榮槇槌槍槙槻樂樋樟樣樫樺樽橘橙橫檀檎檜檢櫂櫓櫛櫻欣欽歎此步歷殆毅每毘毬氣汀汐汝汲沌沓沫洛洲洵洸浩浬涉淀淋淚淨淳淵渚渥渴湊湘湛溜溢溫滉滯漕漣漱澁澪濕濡瀕瀧瀨灘灸灼烏焚焰煉煌煤熙燈燎燒燕燦燭燿爭爲爾牒牟牡牽犀狀狹狼猪獅獸玖玲珀珂珈珊琉琢琥琳琵琶瑚瑛瑞瑳瑶瓜瓢甥甫畠畢疊疋疏瘦皐皓盃盜盡眞眸瞥矩砥砦砧硯碎碓碗碧碩磐磯祁祇祐祕祢祷祿禄禎禪禮禰禱禽禾秤秦稀稔稜稟稻穗穣穰穹穿窄窪窺竣竪竺竿笈笙笠笹筈筑箔箕篇篠簞簾籾粟粥粹糊紐紗紘紬絃絆絢綜綠綴綸綺綾緋緖緣縞縣縱繡繫纂纏纖羚翔翠耀而耶耽聡聽肇肋肴胡胤脩脹腔膏臟臥與舜舵芙芥芦芭芹苑苔苺茄茅茉茜茸荻莉莊莞莫菅菖菩菫菱萄萊萌萠萩萬萱葡董葦葵葺蒐蒔蒙蒲蒼蓉蓑蓬蓮蔓蔣蔦蔭蕃蕉蕎蕗蕨蕪蕾薗薙薩薰藁藏藝藥蘇蘭虛蝦蝶螺蟬蟹蠟衞衿袈袴裝裟裡裳襖覽訊訣註詢詫誼諄諏諒諺謂謠讃讓豹貰賑賣賴赳跨蹄蹟輔輯輿轉轟辰辻辿迂迄迦迪逗這逞逢遁遙遥遼邑郁郞鄭酉醇醉醍醐醬釀釉釘釧銑鋒鋸錄錆錐錘錫鍊鍬鎧鎭鑄閃閏閤阿陀陷隈險隼雀雁雛雜雫霞靖靜鞄鞍鞘鞠鞭頁頌頗顚顯颯飜饗馨馳馴駈駕駿騷驍驗髮魁魯鮎鯉鯛鰯鱒鱗鳩鳳鳶鴨鴻鵜鵬鷄鷗鷲鷹鷺麒麟麿黃黎黑默黛鼎齊龍欄廊朗虜類猪神祥福諸都侮僧勉勤卑嘆器墨層悔憎懲敏暑梅海渚漢煮琢碑社祉祈祐祖祝禍禎穀突節練繁署者臭著視謁謹賓贈逸難響"
# Kokuji (kanji ciptaan Jepang), dipakai bila --kanji kokuji
KOKUJI = "峠畑辻榊込働凪躾枠匂雫椿笹樫凩栃鱈鰯俣杢枡毟畠凧糀麿腺鮗鴫"

KANJI_SETS = {
    "joyo+jinmei": list(JOYO + JINMEI),
    "joyo": list(JOYO),
    "jinmei": list(JINMEI),
    "kokuji": list(KOKUJI),
}

PALETTES = {  # (iris luar, iris dalam)
    "teal":   ((25, 95, 185), (150, 250, 245)),
    "amber":  ((150, 60, 15), (255, 220, 110)),
    "green":  ((20, 120, 65), (190, 255, 140)),
    "violet": ((90, 45, 175), (235, 170, 255)),
    "red":    ((150, 20, 35), (255, 150, 110)),
    "japan":  ((140, 0, 34), (188, 0, 45)),  # iris merah #BC002D
}

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
    "C:/Windows/Fonts/YuGothB.ttc",
    "C:/Windows/Fonts/meiryob.ttc",
    "C:/Windows/Fonts/msgothic.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]


# --------------------------------------------------------------------------
# Utilitas
# --------------------------------------------------------------------------
def find_font(user_font):
    if user_font:
        if not os.path.exists(user_font):
            raise SystemExit(f"Font tidak ditemukan: {user_font}")
        return user_font
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    for pat in ("/usr/share/fonts/**/*CJK*", "/usr/share/fonts/**/*ipa*"):
        hits = glob.glob(pat, recursive=True)
        if hits:
            return hits[0]
    raise SystemExit("Font Jepang tidak ketemu. Pakai --font /path/ke/font.otf")


def parse_hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class GlyphPicker:
    """Memilih karakter: tiap kelompok (hiragana/katakana/kanji) berpeluang sama."""

    def __init__(self, rng, kanji_set):
        self.rng = rng
        self.groups = [HIRAGANA, KATAKANA, KANJI_SETS[kanji_set]]

    def __call__(self):
        return self.rng.choice(self.rng.choice(self.groups))


def finish(img, args):
    if args.circle:
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
        img = img.convert("RGBA")
        img.putalpha(mask)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    img.save(args.out, optimize=True)
    print("Tersimpan:", args.out)


# --------------------------------------------------------------------------
# MODE EYE
# --------------------------------------------------------------------------
(BG, SCLERA, IRIS, PUPIL, HILITE, OUTLINE, RING, RAY, ORB) = range(9)


def place_orbs(rng, eye_f, n, ring_r_in):
    """Lingkaran-lingkaran kecil di luar mata, tidak saling tumpang tindih."""
    orbs = []
    tries = 0
    while len(orbs) < n and tries < 6000:
        tries += 1
        rad = rng.choice([22, 28, 34, 42, 52, 62])
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(150, ring_r_in - rad - 6)
        x, y = CX + dist * math.cos(ang), CY + 10 + dist * math.sin(ang)
        if x - rad < 6 or y - rad < 6 or x + rad > S - 6 or y + rad > S - 6:
            continue
        # harus jauh dari mata (f > 1.5 di sekeliling lingkaran)
        ok = True
        for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            px = int(x + (rad + 14) * math.cos(a))
            py = int(y + (rad + 14) * math.sin(a))
            if 0 <= px < S and 0 <= py < S and eye_f[py, px] < 1.45:
                ok = False
                break
        if not ok or eye_f[int(y), int(x)] < 1.45:
            continue
        if any(math.hypot(x - ox, y - oy) < rad + orad + 12 for ox, oy, orad in orbs):
            continue
        orbs.append((x, y, rad))
    return orbs


def build_eye_maps(args, rng):
    palette = PALETTES[args.palette]
    accent = parse_hex(args.accent) if args.accent else RED

    W, H_UP, H_LOW = 400.0, 235.0, 195.0
    IRIS_R, PUPIL_R = 215.0, 88.0
    cx, cy = CX, CY + 10

    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    rc = np.hypot(xx - CX, yy - CY)  # jarak ke pusat kanvas

    prof = np.clip(1 - (np.abs(dx) / W) ** 1.7, 0, None)
    edge = np.where(dy < 0, H_UP, H_LOW) * prof
    f = np.abs(dy) / np.maximum(edge, 1e-3)
    f[np.abs(dx) >= W] = 9.0

    inside = f < 1.0
    label = np.zeros((S, S), np.uint8)
    label[inside] = SCLERA
    label[(f >= 1.0) & (f < 1.13)] = OUTLINE  # garis kelopak (tanpa alis)
    label[inside & (r < IRIS_R)] = IRIS
    label[inside & (r < PUPIL_R)] = PUPIL
    hx, hy = cx - 72, cy - 82
    label[np.hypot(xx - hx, yy - hy) < 32] = HILITE

    size = np.full((S, S), 22.0, np.float32)
    col = np.zeros((S, S, 3), np.float32)
    col[:] = (30, 30, 42)

    size[label == SCLERA] = (13 + 8 * np.clip(np.abs(dx) / W, 0, 1))[label == SCLERA]
    t = np.clip((r - PUPIL_R) / (IRIS_R - PUPIL_R), 0, 1)
    size[label == IRIS] = (24 - 13 * t)[label == IRIS]
    size[label == PUPIL] = 26
    size[label == HILITE] = 12
    size[label == OUTLINE] = 10

    # warna mata
    shade = 1 - 0.45 * np.clip(f, 0, 1) ** 3
    shade *= 0.72 + 0.28 * np.clip((r - IRIS_R) / 70, 0, 1)
    shade *= 0.88 + 0.12 * np.clip((dy + 240) / 240, 0, 1)
    col[label == SCLERA] = (shade[:, :, None] * np.array([242, 242, 248]))[label == SCLERA]

    outer, inner = (np.array(c, np.float32) for c in palette)
    ang = np.arctan2(dy, dx)
    fiber = 0.86 + 0.14 * np.sin(ang * 30)
    mix = inner * (1 - t)[:, :, None] + outer * t[:, :, None]
    limbal = 1 - 0.55 * np.clip((t - 0.82) / 0.18, 0, 1)
    lid = 0.75 + 0.25 * np.clip((dy + 235) / 170, 0, 1)
    col[label == IRIS] = (mix * (fiber * limbal * lid)[:, :, None] * 1.15)[label == IRIS]
    col[label == PUPIL] = (52, 52, 72)
    col[label == HILITE] = (255, 255, 255)
    col[label == OUTLINE] = (228, 228, 235)

    # ---------------- ornamen di luar mata ----------------
    if args.ornaments != "none":
        # cincin luar (bingkai bundar)
        ring_in, ring_out = 478, 500
        band = (rc >= ring_in) & (rc < ring_out)
        label[band] = RING
        size[band] = 11
        col[band] = (175, 175, 190)
        # cincin kedua tipis berwarna aksen
        band2 = (rc >= 452) & (rc < 466) & (f > 1.3)
        label[band2] = RING
        size[band2] = 8
        col[band2] = accent

        # lingkaran-lingkaran kecil (orb)
        orbs = place_orbs(rng, f, 22, ring_in - 4)
        for i, (ox, oy, orad) in enumerate(orbs):
            d2 = np.hypot(xx - ox, yy - oy)
            m = (d2 < orad) & (label == BG)
            label[m] = ORB
            tt = np.clip(d2 / orad, 0, 1)
            size[m] = (8 + 6 * tt)[m]
            base = np.array(accent if i % 2 == 0 else (230, 230, 238), np.float32)
            col[m] = base[None, :] * (0.6 + 0.4 * (1 - tt[m]))[:, None]

        if args.ornaments == "full":
            # sinar radial di atas/bawah mata
            n_rays = 24
            step = 2 * math.pi / n_rays
            a = np.arctan2(yy - CY, xx - CX)
            d = ((a + step / 2) % step) - step / 2
            perp = rc * np.abs(np.sin(d))
            ray = (perp < 7.5) & (rc > 300) & (rc < 448) & (f > 1.45) & (label == BG)
            label[ray] = RAY
            size[ray] = 8
            col[ray] = (110, 110, 130)

    return label, size, col


def run_eye(args):
    rng = random.Random(args.seed)
    font_path = find_font(args.font)
    print("Font:", font_path)
    label, size_map, col_map = build_eye_maps(args, rng)
    pick = GlyphPicker(rng, args.kanji)

    fonts = {}

    def get_font(sz):
        if sz not in fonts:
            fonts[sz] = ImageFont.truetype(font_path, sz)
        return fonts[sz]

    img = Image.new("RGB", (S, S), (8, 8, 12))
    draw = ImageDraw.Draw(img)
    occ = np.zeros((S, S), bool)
    placed = 0
    for fac in [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.42]:
        for _ in range(args.attempts):
            x = rng.randrange(4, S - 4)
            y = rng.randrange(4, S - 4)
            lab = label[y, x]
            if lab == BG and not args.bg_chars:
                continue
            sz = int(round(size_map[y, x] * fac * rng.uniform(0.92, 1.08)))
            if sz < args.min_size:
                continue
            half = sz * 0.5
            x0, x1, y0, y1 = int(x - half), int(x + half) + 1, int(y - half), int(y + half) + 1
            if x0 < 0 or y0 < 0 or x1 >= S or y1 >= S:
                continue
            q = int(half * 0.9)
            if not (label[y - q, x - q] == lab == label[y + q, x + q]
                    and label[y - q, x + q] == lab == label[y + q, x - q]):
                continue
            if occ[y0:y1, x0:x1].any():
                continue
            occ[y0:y1, x0:x1] = True
            c = col_map[y, x] * rng.uniform(0.88, 1.08)
            c = tuple(int(v) for v in np.clip(c, 0, 255))
            draw.text((x, y), pick(), font=get_font(sz), fill=c, anchor="mm")
            placed += 1
    print("Jumlah karakter:", placed)
    finish(img, args)


# --------------------------------------------------------------------------
# MODE VORTEX
# --------------------------------------------------------------------------
def run_vortex(args):
    """
    Spiral logaritmik r = R * exp(-b*theta) dengan beberapa lengan.
    Ukuran karakter sebanding dengan jaraknya dari pusat, sehingga mengecil
    ke arah pusat (perspektif terowongan). Karakter diputar mengikuti arah
    lengan spiral. Makin ke pusat makin gelap, lalu ada cahaya merah di ujung.
    """
    rng = random.Random(args.seed)
    font_path = find_font(args.font)
    print("Font:", font_path)
    pick = GlyphPicker(rng, args.kanji)
    accent = parse_hex(args.accent) if args.accent else RED
    pal_inner = PALETTES[args.palette][1]
    arm_colors = [(240, 240, 246), accent, pal_inner]

    A = args.arms
    b = args.twist
    R0 = args.outer_radius
    k = (1 - math.exp(-2 * math.pi * b)) / (A * args.gap)  # ukuran = k * r
    r_min = args.min_size / k
    print(f"Lengan: {A}, radius dalam (lubang pusat): {r_min:.0f}px")

    fonts = {}

    def get_font(sz):
        if sz not in fonts:
            fonts[sz] = ImageFont.truetype(font_path, sz)
        return fonts[sz]

    img = Image.new("RGB", (S, S), (6, 6, 10))
    placed = 0

    # urut dari luar ke dalam supaya glyph besar tergambar dulu
    theta_max = math.log(R0 / r_min) / b
    for arm in range(A):
        phase = 2 * math.pi * arm / A
        col_base = np.array(arm_colors[arm % len(arm_colors)], np.float32)
        th = 0.0
        while th < theta_max:
            r = R0 * math.exp(-b * th)
            ang = th + phase
            x = CX + r * math.cos(ang)
            y = CY + r * math.sin(ang)
            sz = int(round(k * r))
            if sz >= args.min_size and -sz < x < S + sz and -sz < y < S + sz:
                # kesan kedalaman: gelap di pusat + gelombang cincin
                depth = (r / R0) ** 0.55
                wave = 0.82 + 0.18 * math.sin(math.log(r) * 14 + phase)
                bright = (0.18 + 0.82 * depth) * wave * rng.uniform(0.9, 1.08)
                c = tuple(int(v) for v in np.clip(col_base * bright, 0, 255))
                ch = pick()
                if args.upright:
                    rot = 0.0
                else:
                    dr = -b * r
                    tx = dr * math.cos(ang) - r * math.sin(ang)
                    ty = dr * math.sin(ang) + r * math.cos(ang)
                    rot = -math.degrees(math.atan2(ty, tx))
                box = int(sz * 1.7) + 4
                m = Image.new("L", (box, box), 0)
                ImageDraw.Draw(m).text((box / 2, box / 2), ch, font=get_font(sz), fill=255, anchor="mm")
                if rot:
                    m = m.rotate(rot, resample=Image.BICUBIC)
                img.paste(c, (int(x - box / 2), int(y - box / 2)), m)
                placed += 1
            # langkah sudut tetap (panjang busur ~ ukuran karakter)
            th += k * 1.0
    print("Jumlah karakter:", placed)

    # cahaya di ujung terowongan
    glow = np.zeros((S, S, 3), np.float32)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rr = np.hypot(xx - CX, yy - CY)
    g = np.exp(-(rr / (r_min * 0.75)) ** 2)
    glow += g[:, :, None] * np.array(accent, np.float32) * 1.0
    arr = np.asarray(img, np.float32)
    arr = np.clip(arr + glow * 0.9, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)

    if args.core_char:
        d = ImageDraw.Draw(img)
        cs = int(r_min * 1.05)
        d.text((CX, CY), args.core_char, font=get_font(cs), fill=(255, 235, 238), anchor="mm")
    finish(img, args)


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Nirmana karakter Jepang 1024x1024")
    sub = ap.add_subparsers(dest="mode", required=True)

    def common(p):
        p.add_argument("--font", help="path font Jepang. Kosong = deteksi otomatis")
        p.add_argument("--seed", type=int, default=1, help="ganti untuk variasi susunan")
        p.add_argument("--palette", choices=PALETTES.keys(), default="teal")
        p.add_argument("--accent", help="warna aksen hex, default #BC002D (merah bendera Jepang)")
        p.add_argument("--kanji", choices=KANJI_SETS.keys(), default="joyo+jinmei")
        p.add_argument("--circle", action="store_true", help="potong bulat (PNG transparan)")
        p.add_argument("--out")

    pe = sub.add_parser("eye", help="mata dari karakter")
    common(pe)
    pe.add_argument("--ornaments", choices=["none", "rings", "full"], default="full",
                    help="ornamen di luar mata: none / rings (cincin+orb) / full (+sinar)")
    pe.add_argument("--attempts", type=int, default=400000)
    pe.add_argument("--min-size", type=int, default=7)
    pe.add_argument("--bg-chars", action="store_true")
    pe.set_defaults(func=run_eye, out_default="output/eye_nirmana.png")

    pv = sub.add_parser("vortex", help="pusaran spiral dengan kesan masuk ke dalam")
    common(pv)
    pv.add_argument("--arms", type=int, default=9, help="jumlah lengan spiral")
    pv.add_argument("--twist", type=float, default=0.18, help="kelengkungan spiral (besar = lebih rapat)")
    pv.add_argument("--gap", type=float, default=1.05, help="kerapatan antar lengan (besar = lebih renggang)")
    pv.add_argument("--outer-radius", type=float, default=560)
    pv.add_argument("--min-size", type=int, default=5)
    pv.add_argument("--upright", action="store_true", help="karakter tidak diputar mengikuti spiral")
    pv.add_argument("--core-char", default="渦", help="karakter di pusat (kosongkan: '')")
    pv.set_defaults(func=run_vortex, out_default="output/vortex_nirmana.png")

    args = ap.parse_args()
    args.out = args.out or args.out_default
    args.func(args)


if __name__ == "__main__":
    main()
