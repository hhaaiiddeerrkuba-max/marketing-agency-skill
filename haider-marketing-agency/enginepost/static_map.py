"""static_map — what every identity option BECOMES in a still post (post mode).

One source of truth for: the identity page (Arabic line under each option in post mode),
references/post-design.md (English table) and the engine (previews.py draws these).
Run `python3 static_map.py md` to print the markdown table, `js` to print the page data.
"""
import json, sys

# code: (Arabic for the page, English recipe for the skill)
M = {
# ---- sizes
'Z1': ('ستوري أو ريل ثابت 9:16، المحتوى بين ١٤٪ و٨٠٪ من الطول', '1080x1920 still; key content between 14% and 80% of the height (story UI safe)'),
'Z2': ('بوست 4:5 الأساسي (+ نسخة دقة مضاعفة)', '1080x1350 default post; also export a 2x copy'),
'Z3': ('بوست مربع، نفس التصميم مرتب من جديد', '1080x1080; re-flow the same build, do not crop'),
'Z4': ('غلاف أو بانر عريض', '1920x1080 banner/cover; stack becomes two columns'),
'Z5': ('ثمبنيل يوتيوب: عنوان كبير ووجه أو منتج', '1280x720 thumbnail; 3-5 words, one subject'),
# ---- backgrounds
'B1': ('أشكال ألوان مضببة ثابتة', 'soft blurred colour blobs (static)'),
'B2': ('تدرج شبكي ناعم ثابت', 'mesh/aurora gradient frozen at its best frame'),
'B3': ('لون واحد هادي', 'plain soft colour'),
'B4': ('تدرج + حبيبات فيلم', 'gradient + film grain 3-7%'),
'B5': ('لوحين زجاج فوق ألوان', 'two frosted glass panels over colour blobs (glass refracts what is behind)'),
'B6': ('نسيج ورقي دافي', 'warm woven paper texture'),
'B7': ('داكنة وبقعة ضوء', 'dark night base with one soft light'),
'BG-MESH': ('تدرج شبكي بأحلى لقطة', 'mesh gradient, best frame'), 'BG-AURORA': ('أشرطة ضوء شفق ثابتة', 'aurora light bands, frozen'),
'BG-GRAIN': ('حبيبات فيلم على تدرج', 'gradient + grain'), 'BG-BLUEPRINT': ('شبكة مخطط أزرق (بس إذا تطلبه)', 'blueprint grid (only on request)'),
'BG-DOTS': ('شبكة نقاط تكبر من المركز', 'dot grid with radial size falloff'), 'BG-ISO': ('شبكة أيزومترية خفيفة', 'faint isometric grid'),
'BG-WAVES': ('موجات طبقات بالأسفل', 'layered waves at the bottom'), 'BG-BLOB': ('كتل سائلة لامعة ثلاثية الأبعاد', 'glossy 3D metaball blobs'),
'BG-BOKEH': ('دوائر ضوء ضبابية بأحجام', 'bokeh circles, depth by size'), 'BG-RAYS': ('أشعة ضوء نازلة', 'god rays from the top'),
'BG-PARTICLES': ('غبار ضوء ثابت', 'scattered light dust'), 'BG-WARP': ('خطوط نجوم من المركز', 'radial star streaks'),
'BG-CODE': ('أعمدة أرقام', 'columns of digits'), 'BG-SYNTH': ('شمس وشبكة منظور 80s', 'synthwave sun + perspective grid'),
'BG-RINGS': ('حلقات رادار', 'concentric rings'), 'BG-STRIPES': ('خطوط قطرية', 'diagonal stripes'),
'BG-HALFTONE': ('نقاط طباعة', 'halftone dots'), 'BG-MEMPHIS': ('أشكال ميمفس 3D موزعة', 'puffy 3D Memphis shapes scattered (OB-MEMPHIS)'),
'BG-MARBLE': ('رخام ألوان', 'liquid marble'), 'BG-SPOT': ('بقعة ضوء على المنتج', 'spotlight cone on the subject'),
'BG-GLASSBLOBS': ('ألوان خلف زجاج مضبب', 'colour shapes behind frosted glass'), 'BG-TOPO': ('خطوط كنتور', 'topographic lines'),
'BG-HEX': ('خلايا سداسية متوهجة', 'glowing hex grid'), 'BG-CONFETTI': ('قصاصات 3D حول العنوان', '3D confetti around the title (OB-CONFETTI)'),
'BG-CLOUDS': ('غيوم كلاي ناعمة', 'soft clay clouds'),
# ---- edges, depth, mood, style
'R0': ('زوايا حادة', 'radius 0'), 'R1': ('زوايا ناعمة 16', 'radius 16'), 'R2': ('زوايا مدورة 28', 'radius 28'), 'R3': ('كبسولة', 'full capsule'),
'D0': ('مسطح بدون ظل', 'flat'), 'D1': ('ظل ناعم تحت البطاقات', 'soft drop shadow'), 'D2': ('زجاج يكسر الخلفية', 'glass surface (refraction, rim, frost)'),
'D3': ('كلاي منفوخ', 'clay: inner light + inner shade + soft shadow'), 'D4': ('عدسة زجاج فوق عنصر مهم', 'one Liquid Glass lens frozen over the key element'),
'V1': ('مساحة كبيرة وعنصر واحد هادي', 'lots of space, one calm object'), 'V2': ('خطوط قطرية وخط ضخم', 'diagonals, huge type, high contrast'),
'V3': ('تباين وضوء وحبيبات', 'contrast, one light, grain, vignette'), 'V4': ('ألوان ومجسمات ونط', 'bright colours, playful 3D, confetti'),
'V5': ('أسود وذهبي ومساحة', 'black/gold, minimal, big margins'), 'V6': ('شبكة وأرقام', 'grid, numbers, cool light'), 'V7': ('ألوان دافية وإنسانية', 'warm grade, human props'),
'G01': ('زجاج سينمائي', 'cinematic glass'), 'G02': ('كارتوني بخط سميك', 'cartoon, thick outline'), 'G03': ('نظيف: خط ومساحة', 'clean type and space'),
'G04': ('معرض: أبيض وفحمي', 'gallery, one accent'), 'G05': ('نيون ليلي', 'night neon glow'), 'G06': ('كولاج قصاصات', 'paper collage'),
'G07': ('سويسري: شبكة وخط كبير', 'Swiss grid'), 'G08': ('كلاي منفوخ', 'soft clay'),
# ---- motion styles -> still form
'M01': ('تسلسل التحول يبين بنفس الصورة', 'morph shown as a sequence of states along one path, last one sharp'),
'M02': ('كلمات بأحجام وأوزان مختلفة', 'kinetic type frozen: mixed sizes, tilts, colours'),
'M03': ('أشكال مسطحة', 'flat 2D shapes'), 'M04': ('مكعبات أيزومترية', 'isometric blocks'),
'M05': ('مجسمات 3D واقعية', 'realistic 3D objects (objects3d)'), 'M06': ('بطاقات زجاج', 'glass cards'),
'M07': ('نص نيون متوهج', 'neon glow text'), 'M08': ('رسم بخط واحد', 'single-line drawing'),
'M09': ('رسم بياني بأعمدة 3D', '3D bar chart (real numbers only)'), 'M10': ('قصاصات ورق بظلال', 'cut-out paper'),
'M11': ('ريترو 80s', 'retro sun and grid'), 'M12': ('ميمفس 3D', 'puffy Memphis shapes'), 'M13': ('تدرج أورورا', 'aurora gradient'),
'M14': ('رسم يدوي', 'hand-drawn lines'), 'M15': ('سبورة طباشير', 'chalkboard'), 'M16': ('كروت واجهة متدرجة', 'stacked UI cards'),
'M17': ('جزيئات', 'particles'), 'M18': ('شبكة مربعات مضيئة', 'lit grid'), 'M19': ('كلاي', 'clay blobs'),
'M20': ('خريطة رحلة: نقاط ومسار', 'board journey as a map: stops + path'), 'M21': ('كتل سائلة لامعة', 'glossy metaballs'),
'M22': ('غلتش: انشقاق ألوان', 'RGB split + slice shift'), 'M23': ('هاف تون', 'halftone'), 'M24': ('طبقات ورق بعمق', 'paper layers'),
'M25': ('لو-بولي', 'low-poly'), 'M26': ('هولوغرام خطوط', 'wireframe hologram'), 'M27': ('كارتون سيل', 'cel cartoon'),
'M28': ('ستوب موشن: مراحل الحركة', 'stop-motion: a few clay states'), 'M29': ('دوتون لونين', 'duotone'), 'M30': ('شخصية مطاطية', 'rubber-hose figure'),
'M31': ('كولاج حروف ملونة', 'type collage'), 'M32': ('بطاقات منقلبة', 'flip tiles mid-flip'), 'M33': ('طبقات بعمق وضباب', 'layered depth with blur'),
'M34': ('واجهة HUD', 'HUD rings and numbers'), 'M35': ('حبر ورخام', 'ink marble'), 'M36': ('كاليدوسكوب', 'kaleidoscope'),
'M37': ('أوريغامي', 'origami facets'), 'M38': ('بكسل 8-بت', 'pixel art'), 'M39': ('إطار داخل إطار', 'nested frames (infinite zoom)'),
'M40': ('تسريب ضوء', 'light leak'),
# ---- animation feel -> still cues
'ANI-SPRING': ('شكل منضغط وخطوط نطّة', 'squash + bounce marks around the object'), 'ANI-FLOW': ('مسار منحني وأشباح خفيفة', 'curved path + faint ghosts'),
'ANI-PHYSICS': ('أشياء مكدسة بوزن وظل تماس', 'stacked objects with contact shadows'), 'ANI-STAGGER': ('عناصر مدرّجة', 'cascading offset items'),
'ANI-BLURIN': ('كلمات من واضح لضبابي', 'words from sharp to blurred'), 'ANI-MORPH': ('تسلسل التحول', 'morph sequence'),
'ANI-BREATHE': ('هالة ناعمة حول العنصر', 'soft halo rings'), 'ANI-TRAIL': ('أثر أشباح ورا العنصر', 'ghost trail'),
'ANI-POP': ('ظهور بنطة: خطوط حول الشي', 'burst marks'), 'ANI-WIPE': ('حافة كشف قطرية', 'diagonal reveal edge'),
'ANI-SLIDE': ('خطوط سرعة من الجنب', 'side speed lines'), 'ANI-DRAW': ('خط نص مرسوم والقلم عليه', 'half-drawn stroke with the pen on it'),
'ANI-LENS': ('عدسة زجاج ثابتة فوق العنصر', 'glass lens frozen on the key item'),
# ---- camera -> angle and depth
'CAM-PUSH': ('لقطة قريبة: المنتج يملي الإطار', 'tight crop, subject fills the frame'), 'CAM-GLIDE': ('لقطة عريضة وخلفية فيها حركة', 'wide shot, background motion blur'),
'CAM-MATCHZOOM': ('إطار داخل إطار', 'frame within frame'), 'CAM-PARALLAX': ('عمق بطبقات وضباب', 'depth layers, near/far blur'),
'CAM-PUNCH': ('ميلان وخطوط ضربة', 'tilted, impact rays'), 'CAM-HOLD': ('لقطة ثابتة بالوسط', 'centred calm frame'),
'CAM-ORBIT': ('زاوية ٣/٤ ومدار منقط', '3/4 angle + dotted orbit'), 'CAM-DIVE': ('شاشة بمنظور كأننا ندخلها', 'screen in perspective'),
'CAM-WHIP': ('تمويه حركة قوي', 'strong horizontal motion blur'), 'CAM-AUTO': ('كل سلايد بزاوية تناسب معناه', 'per-slide angle by meaning'),
# ---- transitions -> carousel joins
'T1': ('نفس الشكل يتحول عبر السلايدات', 'morph across slides'), 'T2': ('إطار يكبر للسلايد الجاي', 'nested frame into next slide'),
'T3': ('تمويه على حافة السلايد', 'motion blur at the slide edge'), 'T4': ('زجاج على حافة السلايدين', 'glass strip on the seam'),
'T5': ('سائل يكمل عبر الحافة', 'liquid crossing the seam'), 'T6': ('وهج أبيض على الحافة', 'white glow on the seam'),
'T7': ('بطاقة نصها بالسلايد الجاي', 'card half on the next slide'), 'T8': ('صورة وحدة ممتدة (بانوراما)', 'one panorama across slides'),
'T-LENS': ('عدسة فوق الحافة', 'lens on the seam'),
# ---- 3D scenes
'D3-PHONE': ('تلفون 3D بزاوية', 'phone in 3D at an angle'), 'D3-MAP': ('خريطة 3D', 'hub map'), 'D3-STAGE': ('مسرح ليلي', 'night stage'),
'D3-CITY': ('مدينة وقت الغروب', 'city at dusk'), 'D3-BOARD': ('بورد من فوق', 'board from above'), 'D3-OBJ': ('مجسمات حرة', 'free 3D objects'),
'D3-MOCK': ('منتج على منصة', 'product on a plinth'), 'D3-FLOAT': ('بطاقة طايرة', 'floating card'), 'D3-LAYERS': ('طبقات منفصلة بعمق', 'exploded layers'),
'D3-NONE': ('بدون 3D', '2D only'),
# ---- pointer motion -> still pointer marks
'C01': ('موجات حول الضغطة', 'click ripple rings'), 'C02': ('هالة تحت المؤشر', 'press halo'), 'C03': ('حلقات هدف', 'target rings'),
'C04': ('أثر نقاط', 'trail'), 'C05': ('نقطة متأخرة شفافة', 'lagging dot'), 'C06': ('المؤشر لاصق بالزر وتوهج', 'magnetic glow'),
'C07': ('مسار منقط منحني', 'dotted curved path'), 'C08': ('مسار ناعم', 'smooth path'), 'C09': ('ثلاث حالات للمؤشر', 'three pointer states'),
'C10': ('ظلال حركة', 'motion ghosts'), 'C11': ('مؤشر مائل', 'tilted pointer'), 'C12': ('مؤشر باهت', 'faded pointer'),
'C-LENS': ('المؤشر عدسة زجاج', 'pointer as a glass lens'),
# ---- glass surface, looks
'GL-TEXT': ('الكلمة نفسها زجاج', 'the word is glass (refracts what is behind)'), 'GL-WINDOW': ('بطاقة زجاج', 'glass window/card'),
'GL-3D': ('مجسم زجاج يكسر الخلفية', 'glass object'), 'GL-MORPH': ('زجاج بأكثر من شكل بتسلسل', 'glass states in sequence'),
'LK-WARM': ('تلوين دافي', 'warm grade'), 'LK-TEAL': ('تيل وبرتقالي', 'teal & orange'), 'LK-FADE': ('باهت فيلمي', 'faded film'),
'LK-BW': ('أبيض وأسود', 'B&W'), 'LK-VHS': ('كاسيت قديم', 'VHS'), 'LK-PASTEL': ('باستيل', 'pastel'), 'LK-NOIR': ('نوار', 'noir'), 'LK-NEON': ('نيون مشبع', 'neon pop'),
# ---- text treatments
'TX-TYPE': ('نص ومؤشر كتابة', 'text + caret'), 'TX-POP': ('كلمة كبيرة بنطة', 'one word bigger with burst marks'),
'TX-MASK': ('سطر نصه مخفي تحت خط', 'line half-revealed under a mask'), 'TX-BLUR': ('كلمات تتضح بالتدريج', 'words sharp→blur'),
'TX-STRETCH': ('كلمة ممدودة', 'stretched word'), 'TX-DECODE': ('رموز فوق الكلمة', 'scrambled glyphs above the word'),
'TX-WAVE': ('كلمات مدرّجة', 'staggered words'), 'TX-SLAM': ('كلمة ضخمة مايلة', 'huge tilted word'),
'TX-HILITE': ('تظليل قلم خلف الكلمة', 'highlighter behind a word'), 'TX-FLIP': ('كلمات بمنظور', 'words in perspective'),
'TX-GRADIENT': ('تدرج داخل الحروف', 'gradient inside letters'), 'TX-NEON': ('نيون', 'neon'),
'TX-KARAOKE': ('كلمة وحدة ملونة والباقي باهت', 'one word coloured, rest dim'), 'TX-SPLIT': ('نص منقسم', 'split line'),
'TX-OUTLINE': ('حدود ثم تعبئة', 'outline then fill'), 'TX-ELASTIC': ('كلمة نازلة بظل', 'dropped word with contact shadow'),
# ---- carousel joins (pro transitions)
'TP-WHIP': ('تمويه حركة', 'motion blur'), 'TP-ZOOM': ('إطار داخل إطار', 'nested frame'), 'TP-MATCH': ('نفس الشكل بنفس المكان بكل سلايد', 'same shape same spot each slide'),
'TP-SHAPE': ('دائرة تكشف السلايد', 'circle reveal'), 'TP-GLITCH': ('غلتش', 'glitch'), 'TP-LEAK': ('تسريب ضوء', 'light leak'),
'TP-PUSH': ('بطاقة تدخل من الجنب', 'card pushing in'), 'TP-CROSSZOOM': ('تكبير بين سلايدين', 'cross zoom'), 'TP-SPIN': ('دوران', 'spin'),
'TP-LIQUID': ('سائل', 'liquid'), 'TP-BLINDS': ('شرائح', 'blinds'), 'TP-GRID': ('مربعات', 'grid tiles'), 'TP-PAGE': ('زاوية صفحة مقلوبة', 'page curl'),
'TP-FLASH': ('وهج', 'flash'),
# ---- effects
'FX-RGB': ('انشقاق ألوان', 'chromatic split'), 'FX-SHAKE': ('ميلان وخطوط ضربة', 'tilt + impact lines'), 'FX-SPEED': ('خطوط سرعة', 'speed lines'),
'FX-PUNCH': ('كلمة ضخمة بإشعاع', 'big word + rays'), 'FX-FLASHF': ('وهج أبيض', 'white flash glow'), 'FX-VIGNETTE': ('تعتيم الأطراف', 'vignette'),
'FX-FLARE': ('لمعة عدسة', 'lens flare'), 'FX-SHINE': ('لمعة قطرية على البطاقة', 'diagonal shine'), 'FX-RIPPLE': ('موجات ضغطة', 'click rings'),
'FX-BURST': ('جسيمات طالعة من المركز', 'particle burst'), 'FX-PARALLAX': ('طبقات بعمق', 'depth layers'), 'FX-FILMBURN': ('وهج ناري', 'film burn glow'),
'FX-FREEZE': ('ختم على المنتج', 'stamp over the product'), 'FX-RAMP': ('أشباح متقاربة ثم متباعدة', 'ghost spacing fast→slow'),
'FX-SCAN': ('خطوط شاشة', 'scanlines'), 'FX-ZOOMBLUR': ('نسخ شبحية تكبر', 'radial ghost copies'),
# ---- storyboard -> post/carousel structure
'SB-PSC': ('كاروسل: مشكلة · حل · نتيجة · دعوة', 'carousel problem → solution → result → CTA'), 'SB-BA': ('قبل/بعد بنفس الصورة', 'before/after split'),
'SB-LIST': ('قائمة ١-٢-٣', 'numbered list'), 'SB-QA': ('سؤال وجوابه بالسلايد الجاي', 'question, answer next slide'),
'SB-JOURNEY': ('خريطة رحلة', 'journey map'), 'SB-ZOOM': ('إطار داخل إطار', 'nested frames'), 'SB-REVEAL': ('ستارة تنكشف عن المنتج', 'curtain reveal'),
'SB-STAT': ('رقم كبير وأعمدة', 'big stat + bars'),
# ---- principles, light
'MP-EASE': ('مسافات تقل بالآخر', 'ghost spacing eases out'), 'MP-WINDUP': ('رجعة قبل الانطلاق', 'anticipation pose'), 'MP-FOLLOW': ('ذيل يكمل', 'follow-through trail'),
'MP-ARC': ('مسار بقوس', 'arc path'), 'MP-SQUASH': ('انضغاط على الأرض', 'squash on contact'), 'MP-OVERSHOOT': ('علامات ارتداد', 'overshoot marks'),
'MP-SECOND': ('لمسات صغيرة ويا العنصر', 'secondary sparkles'), 'MP-WEIGHT': ('وزن وظل تماس', 'weight, contact shadow'),
'LI-SPOT': ('بقعة ضوء', 'spotlight'), 'LI-RIM': ('ضوء حافة', 'rim light'), 'LI-GLOW': ('توهج', 'glow'), 'LI-DIM': ('تعتيم إلا المهم', 'dim to focus'),
'LI-GOLD': ('ضوء ذهبي', 'golden light'), 'LI-FLAT': ('مسطح', 'flat light'),
# ---- narrative, CTA, HUD
'NR-PROBLEM': ('يبدأ بمشكلة', 'open on a problem'), 'NR-MECH': ('السبب بصورة', 'cause shown as a picture'), 'NR-RULES': ('قاعدة بكل سلايد', 'one rule per slide'),
'NR-ONE': ('فكرة وحدة', 'one idea'), 'NR-LOOP': ('سؤال يفتح سؤال', 'question chain'), 'NR-PROOF': ('رقم حقيقي ومصدره', 'real dated proof only'),
'CT-KEYWORD': ('حقل رسالة بالكلمة', 'message field with the keyword'), 'CT-SAVE': ('علامة حفظ كبيرة', 'save icon CTA'), 'CT-SEND': ('دزّه لصاحبك', 'send CTA'),
'CT-DM': ('راسلني', 'DM CTA'), 'CT-END': ('سلايد أخير بالحساب', 'end slide with handle'),
'HD-TRACKS': ('مسارات تقدم', 'progress tracks'), 'HD-CHECK': ('قائمة صح', 'checklist'), 'HD-WAVE': ('موجة صوت ديكور', 'waveform decor'),
}

# post-only sections (page + card)
POST_SECTIONS = [
    ('ly', 1, 'sz', 'تخطيط البوست', 'وين يكون العنوان والمنتج والسعر.', [
        ('LY-CENTER', 'وسط مكدس', 'عنوان، منتج، سعر، زر', 'centred stack: title, object, price card, CTA'),
        ('LY-HERO', 'رقم أو كلمة بطل', 'كلمة أو رقم ضخم يملي البوست', 'one hero word/number fills the post'),
        ('LY-SPLIT', 'نصين', 'صورة جهة ونص جهة', 'split: image one side, copy the other (copy on the right in Arabic)'),
        ('LY-GRID', 'شبكة منتجات', '٢×٢ بطاقات', '2x2 product cards'),
        ('LY-DIAG', 'قطري', 'لوح مايل وحركة', 'diagonal plate, energetic'),
        ('LY-FRAME', 'إطار منتج', 'المنتج داخل قوس أو دائرة', 'product inside an arch/circle frame'),
        ('LY-LIST', 'قائمة مزايا', 'علامات صح', 'feature checklist'),
        ('LY-QUOTE', 'اقتباس', 'جملة كبيرة (مثال أو رأي حقيقي فقط)', 'big quote (real or labelled example only)')]),
    ('ph', 1, 'dp', 'معالجة الصور (صورك الحقيقية)', 'شلون تنعرض صورتك أو صورة منتجك.', [
        ('PH-CUTOUT', 'قص بدون خلفية', 'المنتج مقصوص بظل', 'background removed, soft shadow'),
        ('PH-FRAME', 'إطار', 'إطار أبيض', 'white frame'), ('PH-ROUND', 'دائرة', 'قص دائري', 'circle crop'),
        ('PH-POLAROID', 'بولارويد', 'صورة مايلة بإطار', 'tilted polaroid'), ('PH-DUOTONE', 'دوتون', 'لونين من هويتك', 'duotone in card colours'),
        ('PH-GLASS', 'زجاج فوق الصورة', 'بطاقة نص زجاجية', 'glass caption card on the photo')]),
    ('ob', 2, 'd3', 'مجسمات 3D واقعية للبوست', 'مجسمات مرسومة بإضاءة حقيقية. تنحط بس وين الكلام يحتاجها.', None),
    ('cs', 2, 'tr', 'عدد سلايدات الكاروسل', 'للكاروسل بس.', [
        ('CS-3', '٣ سلايدات', 'قصير', '3 slides'), ('CS-5', '٥ سلايدات', 'متوسط', '5 slides'),
        ('CS-7', '٧ سلايدات', 'شرح', '7 slides'), ('CS-10', '١٠ سلايدات', 'كامل', '10 slides')]),
    ('cr', 2, 'cs', 'ربط سلايدات الكاروسل', 'شلون تحس السلايدات وحدة متصلة.', [
        ('CR-PANO', 'بانوراما', 'صورة وحدة ممتدة', 'one panorama across slides'), ('CR-THREAD', 'خط واحد', 'خط يكمل عبر السلايدات', 'one line continues'),
        ('CR-OBJ', 'نفس المجسم يمشي', 'المجسم يتنقل', 'same object travels'), ('CR-NUM', 'ترقيم', '١، ٢، ٣', 'numbered steps')]),
]

VIDEO_ONLY_KEYS = ['so', 'ed']          # hidden in post mode
CAROUSEL_ONLY_KEYS = ['tr', 'tp', 'cs', 'cr']
STATIC_TYPES = ['بوست', 'كاروسل', 'غلاف', 'ثمبنيل']
POST_TITLES = {  # section titles in post mode
    'ms': 'ستايل الأشكال بالبوست (40)', 'an': 'إحساس الحركة بصورة ثابتة', 'cm': 'الزاوية والعمق (بدل حركة الكاميرا)',
    'tr': 'ربط السلايدات (بدل الانتقالات)', 'tp': 'وصلات احترافية بين السلايدات', 'bk': 'الخلفيات (لقطة ثابتة)',
    'tx': 'معالجة النص', 'fx': 'مؤثرات ثابتة', 'sb': 'بنية البوست أو الكاروسل', 'mp': 'إحساس الحركة (مبادئ)',
    'pt': 'عنصر الإشارة بالبوست', 'pm': 'أثر الإشارة (ثابت)', 'd3': 'مشاهد 3D ثابتة', 'ct': 'الدعوة بالبوست', 'hd': 'عنصر ثابت بالتصميم',
    'nr': 'بنية الرسالة', 'li': 'الإضاءة', 'gl': 'الزجاج كسطح', 'lg': 'ألوان اللقطة',
}


def objects():
    sys.path.insert(0, __file__.rsplit('/', 1)[0])
    import objects3d as O
    return [(k, v[0], '', 'objects3d ' + k) for k, v in O.OBJECTS.items()]


def md():
    out = ['| code | in a still post |', '|---|---|']
    for k, (ar, en) in M.items():
        out.append(f'| {k} | {en} |')
    return '\n'.join(out)


def js():
    sections = []
    for k, s, after, t, h, items in POST_SECTIONS:
        its = items if items is not None else [(c, n, 'مجسم ثلاثي الأبعاد', f'realistic 3D object, enginepost/objects3d.py {c}') for c, n, _, _ in objects()]
        sections.append(dict(k=k, s=s, after=after, t=t, h=h, items=[list(x) for x in its]))
    data = dict(desc={k: v[0] for k, v in M.items()}, sections=sections, hide=VIDEO_ONLY_KEYS, car=CAROUSEL_ONLY_KEYS,
                types=STATIC_TYPES, titles=POST_TITLES)
    return json.dumps(data, ensure_ascii=False)


if __name__ == '__main__':
    print(md() if (len(sys.argv) > 1 and sys.argv[1] == 'md') else js())
