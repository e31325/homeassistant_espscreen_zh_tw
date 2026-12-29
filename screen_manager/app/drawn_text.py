"""A text as a screen can draw it (docs/ICONS.md, "An icon in a text"; docs/RESPONSIVE.md, "Fonts").

The screens' text fonts carry `GLYPHS` and nothing else, and LVGL draws a box for a character a font lacks. So a text
that is only shown (a tile's name, an event's title, a track's title and artist, a room) goes through `words`:

- a character of the set stays;
- a known emoji becomes the Material Design icon that stands for it (`EMOJI`), as that icon's own character, when the
  screen being written for draws icons in a text (the word `text_icons` in its Screen features, firmware 0.70.0:
  components/smart_display/text_icons.h hangs an icon font behind each text font) and carries that icon
  (tile_icons.carried: the fixed set, or one of the screen's own);
- a letter with an accent the fonts lack folds to what they have;
- anything else is left out, with the space it leaves doubled or at an end.

A firmware that does not say the word gets the same text without the icons, so nothing changes for it but the box.
What goes back to Home Assistant as it was sent (a select's option, a light's effect, a player's source) is not such a
text: the screen sends those words back, so they go through core.short, which only cuts.

Nothing here knows a screen: the manager sets what the screen being served draws around what it sends to it
(`drawing(icons, in_text)`), as tile_icons.carrying did before it.
"""
import contextvars
import unicodedata

import i18n
import tile_icons

# The characters the screens' text fonts carry (the five glyph lists of packages/core.yaml; tests/test_header_bar.py
# keeps them equal): every letter European languages write with since app 0.2.90, and every printable ASCII character
# and three hearts since firmware 0.36.0.
GLYPHS = frozenset('<>—&@!,.?"%()+-_:°0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz/…·•\'#*=;²³µ–$^~|`[]{}\\×©®™¢¥§♡♥❤ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿĄąĆćĘęŁłŃńŚśŹźŻżČčĎďĚěŇňŘřŠšŤťŮůŽžĹĺĽľŔŕŐőŰűĂăȘșȚțĐđĀāĒēĢģĪīĶķĻļŅņŪūĖėĮįŲųĞğİıŞşĊċĠġĦħŴŵŶŷĿŀŒœŸ„“”‘’«»‹›¿¡€£')
# The letters of firmware from before the languages (0.2.75 and older), which gets what it can draw.
LEGACY_GLYPHS = frozenset("<>—&@!,.?\"%()+-_:°0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyzäöüÄÖÜß/…·'#*=;²³µéèëêïîóôàáâçñúû–")
# The letters of a language written in another script, which a screen built in that language carries beside GLYPHS
# (packages/core.yaml's SCRIPT_GLYPHS_<SCRIPT>, a test keeps the two equal; docs/TRANSLATING.md, "Letters"): its
# translation file's `_meta.script` names the list.
SCRIPT_GLYPHS = {'cyrillic': frozenset('АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдежзийклмнопрстуфхцчшщъыьэюяЁё№'),
                 'han': frozenset('±÷ˇˉˊˋ˙―‧‰′‵※℃℉ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ←↑→↓↖↗↘↙∕√∞∟∠∥∩∪∫∮∴∵≠≡≦≧⊕⊙⊥⊿⋯─│┌┐└┘├┤┬┴┼═╱╲╳■□▲△▼▽◆◇○◎●◢◣◤◥★☆♀♂、。〇〈〉《》「」『』【】〔〕〜ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦㄧㄨㄩ㊣㚬㛄㛢㨗㶈㷍䕒䭲一丁七万丈三上下不与丏丐丑且丕世丘丙丞丟並丫中丰串丸丹主丼乂乃久么之乍乎乏乒乓乖乘乙乜九乞也乩乳乾亂了予事二于云互亓五井亘亙些亞亟亡亢交亥亦亨享京亭亮亳亷亹人什仁仂仃仄仆仇仉今介仍仔仕他仗付仙仝仞仟仡代令以仨仰仱仲仳仵件价任份仿企伃伈伉伊伋伍伎伏伐休伕众优伙伝伯估伴伶伸伺伻似伽佁佃但佇佈位低住佐佑体佔何佗佘余佚佛作佝佞佟你佢佣佧佩佬佯佰佳佴併佶佺佻佼佾使侃侄來侈侊例侍侏侑侒侔侖侗侘供依侞侮侯侵侶侷侹便俁係促俄俊俋俍俎俏俐俑俗俘俚保俞俟俠信俥俬修俯俱俳俵俶俸俺俽俾倀倆倉個倌倍倏們倒倔倖倘候倚倛倜倞借倡倢倣倥倦倧倨倩倪倫倬倭值偃假偈偉偌偎偏偕做停偟健偭偲側偵偶偷偺偽傀傅傌傍傑傖傘備傚傛傜傢傣催傭傯傲傳傴債傷傻傾僂僅僇僉僎像僑僕僖僚僥僧僩僭僮僱僵價僻儀儁儂億儆儇儈儉儐儒儔儕儘償儡優儫儲儳儷儸儺儻儼儿兀允元兄充兆兇先光克兌免兒兔兕兗党兜兢入內全兩兪八公六兮共兵其具典兼冀円冇冉冊再冏冑冒冕冗冠冢冤冥冪冬冰况冶冷冼冽凃凄准凈凊凋凌凍凜凝几凡凭凰凱凳凶凸凹出函刀刁刃分切刈刊刎刑划刖列初判別刨利刪刮到制刷券刺刻剁剃則剉削剋剌前剎剔剖剛剜剝剩剪剮副割剴創剷剽剿劃劄劇劈劉劊劍劑劓力功加劣劦助努劫劬劭効劻劼劾勁勃勅勇勉勍勐勒動勖勗勘務勛勝勞募勢勣勤勦勰勳勵勸勺勻勾勿包匆匈匍匏匐匕化北匙匝匠匡匣匪匭匯匱匹匾匿區十千卅升午卉半卍卑卒卓協南博卜卞占卡卦卬卮卯印危卲即卵卷卸卹卻卿厂厄厘厚厝原厥厦厭厲去叁參又叉及友双反叔取受叙叛叟叡叢口古句另叨叩只叫召叭叮可台叱史右叵叶司叻叼吁吃各吆合吉吊吋同名后吏吐向吒吔君吝吞吟吠否吧吩含听吭吮吱吳吵吶吸吹吻吼吽吾呀呂呃呆呈告呎呔呢呣呤呦周呯呱味呵呶呷呸呻呼命呿咀咁咂咄咅咆咈咋和咎咏咐咒咔咕咖咘咚咥咦咧咨咩咪咫咬咭咯咱咲咳咸咻咽咾咿哀品哂哄哆哇哈哉哎哏哖哞員哢哥哦哧哨哩哪哭哮哲哺哼哽哿唁唄唆唇唉唎唏唐唑唔唚唧唬唭售唯唰唱唳唵唷唸唾啁啃啄啅商啊問啐啓啕啖啗啜啞啟啡啣啤啥啦啪啵啶啷啻啼啾喀喂喃善喆喇喉喊喋喎喏喔喘喙喚喜喝喟喧喨喪喫喬喭單喱喲喳喵喻嗄嗅嗆嗇嗉嗎嗑嗒嗓嗔嗖嗚嗜嗝嗟嗡嗣嗤嗥嗦嗨嗩嗯嗲嗶嗷嗽嗾嘀嘆嘈嘉嘌嘍嘎嘏嘐嘒嘓嘔嘖嘗嘛嘜嘞嘟嘧嘩嘪嘮嘯嘰嘲嘴嘶嘸嘹嘻嘿噁噌噍噎噓噗噘噙噠噢噤噥器噩噪噫噬噯噱噴噶噸噹嚀嚅嚆嚇嚎嚏嚐嚓嚕嚞嚥嚦嚨嚮嚳嚴嚶嚷嚼囀囁囂囈囉囊囌囍囑囓囔囗囚四囝回囟因囡囤囧囪囫囮困囷囹固囿圃圄圇圈圉國圍園圓圖團圜土圣在圩圬圭圮圯地圳圻圾址坂均坊坋坌坍坎坏坐坑坔坡坤坦坨坩坪坯坳坵坷坼垂垃型垓垚垛垠垢垣垮垵埂埃埆埋城埏埒埔埕埗埜域埠埡埤埭埴埵執培基埼堀堂堃堅堆堇堉堊堝堠堡堤堪堯堰報場堵堺塊塋塌塍塏塑塒塔塗塘塚塞塢塤塩填塭塱塲塵塹塽塾墀境墅墉墊墓墘墜增墟墦墨墩墮墳墻墾壁壅壇壎壑壓壕壘壙壞壟壢壤壩士壬壯壹壺壼壽夆夏夔夕外夙多夜夠夢夤夥大天太夫夬夭央夯失夷夸夾奀奄奇奈奉奎奏奐契奔奕套奘奚奠奢奧奩奪奭奮女奴奶奸她好妁如妃妄妊妍妏妒妓妖妗妘妙妝妞妡妣妤妥妦妧妨妮妯妲妳妹妻妾姁姃姆姈姉姊始姍姎姐姑姒姓委姘姚姜姝姣姤姥姦姨姪姫姬姮姳姵姸姻姿威娃娉娌娑娓娗娘娛娜娟娠娣娥娩娪娳娶娸娼婀婁婆婉婊婌婍婕婗婚婞婢婣婦婧婪婬婭婷婿媁媃媄媐媒媓媖媗媚媛媜媞媧媮媲媳媺媼媽媾嫁嫂嫃嫄嫆嫈嫉嫋嫌嫕嫖嫗嫘嫙嫚嫡嫣嫥嫦嫩嫵嫺嫻嬃嬅嬈嬉嬋嬌嬑嬖嬗嬙嬛嬝嬡嬣嬤嬨嬪嬫嬬嬭嬰嬲嬴嬸嬿孀孃孅孆孋孌孍子孑孓孔孕孖字存孚孛孜孝孟孢季孤孥孩孫孬孰孱孳孵學孺孽孿它宅宇守安宋完宏宓宕宗官宙定宛宜客宣室宥宦宬宭宮宰害宴宵家宸容宿寀寂寄寅密寇富寐寒寓寔寗寘寞察寡寢寤寥實寧寨審寫寬寮寯寰寳寵寶寸寺封射將專尉尊尋對導小少尖尚尢尤尪尬就尷尸尹尺尻尼尾尿局屁屄居屆屈屋屌屍屎屏屐屑展屘屙屜屠屢屣層履屨屬屭屯山屹岈岌岍岐岑岔岡岢岦岩岫岬岭岱岳岷岸峇峋峒峙峨峪峭峮峯峰峱峴峵島峻峽崁崆崇崋崎崐崑崔崖崗崙崚崛崟崠崢崤崧崩崴崽嵂嵇嵊嵋嵌嵎嵐嵙嵩嵯嶂嶄嶇嶙嶝嶠嶢嶧嶸嶺嶼嶽巉巍巒巔巖川州巡巢工左巧巨巫差己已巳巴巷巽巾巿市布帆希帑帔帕帖帘帙帚帛帝帟帥師席帳帶帷常帽幀幃幄幅幌幔幕幗幛幟幡幢幣幫干平年并幸幹幻幼幽幾庄庇床序庒底庖店庚府庠度座庫庭庵庶康庸庹庾廁廂廄廈廉廊廍廓廖廚廝廟廠廡廢廣廨廬廳延廷廸建廼廾廿弁弄弈弊弋弍式弒弓弔引弗弘弛弟弢弦弧弩弭弱弳張強强弼彆彈彊彌彎彗彘彙彝彞彡形彣彤彥彧彩彪彫彬彭彰影彷役彼彿往征待徇很徉徊律後徐徑徒得徘徙徜從徠御徨復循徬徭微徵德徹徼徽心必忌忍忐忑忒忖志忘忙忝忞忠忡忤忪快忮忱念忸忻忽忿怎怏怒怔怕怖怙怛怜思怠怡急怦性怨怩怪怫怯怵恁恂恃恆恍恐恒恕恙恢恣恤恥恨恩恪恫恬恭息恰恿悄悅悉悊悌悍悔悖悚悛悟悠患悧您悰悱悲悴悵悶悸悻悼悽情惆惇惊惋惑惕惘惚惜惟惠惡惦惰惱惲想惴惶惹惺惻愀愁愆愈愉愍愎意愔愕愚愛愜感愣愧愫愴愷愽愾愿慄慇慈態慌慍慎慓慕慘慚慝慟慢慣慧慨慫慮慰慳慵慶慷慼慾憂憊憋憎憐憑憓憔憙憚憤憧憨憩憫憬憮憲憶憾懂懃懇懈應懊懋懌懍懟懣懦懨懲懵懶懷懸懺懼懾懿戀戇戈戊戌戍戎成我戒戕或戚戛戟戡戢戩截戮戰戲戳戴戶戽戾房所扁扇扈扉手才扎扑扒打扔托扛扞扣扦扭扮扯扱扳扶批扼找承技抄抉把抑抒抓抔投抖抗折抨披抬抱抵抹押抽抿拂拄拆拇拈拉拊拋拌拍拎拏拐拒拓拔拕拖拗拘拙拚招拜括拭拮拯拱拳拴拷拼拽拾拿持挂指挈按挎挑挖挨挪挫振挲挹挺挽挾捂捃捅捆捉捋捌捍捎捏捐捕捧捨捩捫据捱捲捶捷捺捻捽掀掂掃掄授掉掌掏掐排掖掘掙掛掠採探掣接控推掩措掬掮掯掰揀揄揆揉揍描提插揖揚換揠握揣揩揪揭揮援揶揹搆損搏搐搓搔搖搗搜搞搥搧搪搬搭搴搵搶搽搾摀摁摃摑摒摔摘摜摟摧摩摭摯摳摶摸摹摺摻撂撇撈撐撒撓撕撙撚撞撢撣撤撥撩撫撬播撮撰撲撳撻撼撾撿擀擁擂擄擅擇擊擋操擎擒擔擘據擠擢擣擤擦擬擯擰擱擲擴擷擺擻擼擾攀攆攏攔攖攘攙攜攝攢攣攤攥攪攫攬支收攸改攻放政故效敉敍敏救敔敕敖敗敘教敝敞敢散敦敬敲整敵敷數敻斂斃文斈斌斐斑斕斗料斛斜斟斡斤斥斧斫斬斯新斳斷方於施旁旂旃旅旆旋旌旎族旒旖旗既日旦旨早旬旭旱旺旻旼昀昂昃昆昇昉昊昌明昏易昔昕昜昝星映昤春昧昨昫昭是昰昱昴昵昶昺晁時晃晅晉晊晋晌晏晒晙晚晛晝晞晟晢晤晦晧晨晬普景晰晴晶晷晸智晾暄暇暈暉暌暍暎暐暑暖暗暘暝暟暠暢暨暫暮暱暴暵暸暹暻暾曄曆曇曈曉曌曏曖曙曛曜曝曠曣曦曩曬曰曲曳更曷書曹曼曾替最會月有朋服朔朕朗望朝期朦朧木未末本札朮朱朴朵朶机朽杆杈杉杌李杏材村杓杕杖杙杜杞束杠杪杭杯杰東杲杳杵杷杼松板极枇枉枋析枒枓枕林枚果枝枯枰枳枴枵架枷枸枻柁柄柊柏某柑柒染柔柘柙柚柜柝柞柢查柩柬柯柱柳柴柵柺柿栃栓栖栗校栢栩株栴核根格栽桀桁桂桃桄桅框案桉桌桎桐桑桓桔桶桾桿梁梃梅梆梏梓梔梗梘條梟梠梡梢梣梧梨梭梯械梱梳梵棄棉棊棋棍棒棓棕棖棗棘棚棟棠棡棣棧棨森棱棲棵棹棺棻棼椀椅椈椉椋椌植椎椏椒椪椰椲椹椽椿楀楂楊楓楔楗楙楚楝楞楟楠楢楣楦楨楫業楮楴極楷楸楹概榆榎榔榕榖榛榜榤榧榨榫榭榮榴榷榻榿槁槃構槌槍槐槑槓槙槤槨槭槲槳槶槺槻槽槿樁樂樅樊樑樓樘標樞樟模樣樨樫樵樸樹樺樽樾橄橇橈橋橘橙橞機橡橢橦橫橾橿檀檄檉檍檎檐檔檗檜檠檢檣檥檬檮檯檳檸檻櫂櫃櫓櫚櫛櫝櫞櫟櫥櫨櫪櫫櫬櫳櫸櫺櫻欄欉權欏欐欒欖欝欠次欣欲欷欸欹欺欽款歃歆歇歉歌歎歐歙歛歟歡止正此步武歧歪歲歷歸歹死歿殂殃殄殆殉殊殍殖殘殛殞殤殫殭殮殯殲段殷殺殼殿毀毅毆毋母每毒毓比毖毗毘毛毫毬毯毽氂氅氈氏氐民氓气氕氖氘氙氚氛氟氡氣氤氦氧氨氪氫氬氮氯氰氳水永氹氾汀汁求汆汎汐汕汗汘汙汛汜汝汞江池污汨汩汪汯汰汲汴汶決汽汾沁沂沃沄沅沆沇沈沉沌沍沏沐沒沓沔沖沙沚沛沫沬沭沮沱河沸油沺治沼沽沾沿況泂泄泅泉泊泌泑泓泔法泖泗泙泛泠泡波泣泥注泫泮泯泰泱泳泵洁洄洋洌洎洒洗洙洛洞津洧洨洩洪洫洮洱洲洳洵洶洸洹洺活洽派流浙浚浜浡浣浤浥浦浩浪浬浮浯浲浴海浸浹浿涂涅涇消涉涌涎涒涓涔涕涪涮涯液涴涵涸涼涿淀淂淄淅淆淇淋淌淑淒淖淘淙淚淝淞淡淤淥淦淨淩淪淫淬淮淯深淳淵混淹淺添淼清渙渚減渝渟渠渡渣渤渥渦温測渭港渲渴游渺渼渾湃湄湉湊湋湍湎湑湔湖湘湛湜湞湟湣湧湫湮湯湲湳湶溉溎溏源準溘溚溜溝溟溢溥溦溪溫溯溱溴溶溺溼滂滄滅滇滉滋滌滎滑滓滔滕滙滬滯滲滴滷滸滾滿漁漂漆漉漏漓演漕漚漠漢漣漩漪漫漬漯漱漲漳漸漾漿潁潑潓潔潘潛潞潟潢潣潤潦潭潮潯潰潲潸潺潼潾澀澂澄澆澇澈澍澎澐澔澗澠澡澤澦澧澪澱澳澴澶澹激濁濂濃濕濘濛濟濠濡濤濫濬濮濯濰濱濺濾瀅瀆瀉瀋瀏瀑瀕瀘瀚瀛瀝瀞瀟瀠瀣瀧瀨瀰瀲瀾灃灌灑灘灝灞灣灤灧灩火灯灰灶灸灼災炅炆炊炎炒炔炕炘炙炤炫炬炭炮炯炳炷炸為烈烊烋烏烔烘烙烜烝烟烤烯烱烴烷烹烽焄焉焊焌焓焗焙焚焜焠無焢焦焯焰焱然煆煇煉煊煋煌煎煒煖煙煚煜煞煤煥煦照煨煩煬煮煲煸煽熀熄熊熏熒熔熗熙熟熠熨熬熱熲熵熹熾燁燃燄燈燉燊燎燐燒燔燕燙燜營燠燥燦燧燬燭燮燴燻燼燾燿爆爌爍爐爛爨爪爬爭爰爵父爸爹爺爻爽爾爿牆片版牌牒牖牘牙牛牝牟牠牡牢牧物牯牲牴特牽犀犁犂犄犇犒犖犛犢犧犬犯犰犽狀狂狄狎狐狒狗狙狠狡狩狳狷狸狹狻狼狽猁猊猋猓猖猗猙猛猜猝猞猢猥猩献猴猶猷猻猾猿獄獅獎獐獒獗獠獨獪獰獲獴獵獷獸獺獻獼獾玀玄玅玆率玉王玎玓玕玖玗玘玟玠玢玥玦玨玩玫玲玳玴玶玷玹玻玿珀珂珅珆珈珉珊珍珏珒珓珖珙珝珞珠珣珥珦珧珩珪班珮珳珵珺珽現琁球琄琅理琇琉琊琍琚琛琡琢琣琤琥琦琨琩琪琬琮琯琰琲琳琴琵琶琹琺琼琿瑀瑁瑂瑄瑈瑋瑒瑕瑗瑙瑚瑛瑜瑝瑞瑟瑠瑢瑣瑤瑧瑨瑩瑪瑭瑮瑯瑰瑱瑲瑳瑺瑽瑾璀璁璃璆璇璈璉璊璋璐璘璜璞璟璠璣璥璦璧璨璩環璵璸璻璽璿瓅瓈瓊瓌瓏瓔瓖瓘瓚瓛瓜瓞瓠瓢瓣瓤瓦瓮瓴瓶瓷甄甌甍甕甘甚甜生甡產甥甦用甩甫甬甭甯田由甲申男甸町甽甾畀畇畊畋界畎畏畑畔留畚畛畜畝畢略畦番畫畬畯異當畸畹畿疆疇疊疋疏疑疔疙疚疝疣疤疥疫疱疲疳疵疸疹疼疽疾痀痂病症痊痍痒痔痕痘痙痛痞痠痢痣痤痧痰痱痲痳痴痹痺痼痾痿瘀瘁瘉瘋瘍瘓瘖瘜瘝瘟瘠瘡瘢瘤瘦瘧瘩瘴瘸瘺瘻療癆癇癈癌癒癖癘癟癡癢癤癥癩癬癭癮癰癱癲癸登發白百皂的皆皇皈皋皎皓皖皙皚皜皞皤皮皰皴皸皺皿盂盃盅盆盈益盍盎盒盔盛盜盞盟盡監盤盥盧盪目盯盲直相盹盼盾省眇眈眉看眙眛眞真眠眥眨眩眭眯眶眷眸眺眼眾着睆睇睎睏睚睛睜睞睡睢督睥睦睨睪睫睬睹睽睿瞄瞅瞇瞋瞌瞎瞑瞞瞟瞠瞥瞧瞪瞬瞭瞰瞳瞻瞼瞽瞿矇矓矗矚矛矜矞矢矣知矧矩矬短矮矯石矸矽砂砌砍砒研砝砠砡砥砦砧砭砰砲破砵砷砸硃硅硍硎硐硒硝硦硫硬确硯硼硿碁碇碉碌碎碑碓碕碗碘碟碣碧碩碰碳碴確碼碾磁磅磊磋磐磔磕磘磚磡磧磨磬磯磴磷磺礁礎礑礙礡礦礪礫礬礴示礽社祀祁祂祆祇祈祉祐祓祕祖祗祚祛祜祝神祟祠祢祤祥票祭祺祿禁禇禍禎福禑禔禕禚禛禤禦禧禪禮禰禱禳禹禺禽禾禿秀私秈秉秋种科秒秘秜秝租秣秤秦秧秩秬秭秸移稀稅稈程稍稔稗稘稚稜稞稟稠種稱稷稹稻稼稽稿穀穆穌積穎穗穠穡穢穩穫穰穴究穹空穿突窄窈窒窕窖窗窘窟窠窣窩窪窮窯窳窸窺窿竄竅竇竈竊立竑站竝竟章竣童竦竪竫竭端競竹竺竽竿笆笈笏笑笙笛笞笠符笨笪笫第笭笳筆等筊筋筌筍筎筏筐筑筒答策筠筧筮筱筳筴筵筷箂箇箋箍箏箐箔箕算箝箠管箬箭箱箴箸節篁範篆篇築篋篌篙篛篝篠篡篤篦篩篪篳篷篾簇簋簌簍簑簞簡簣簧簪簫簷簸簽簾簿籀籃籌籍籐籙籟籠籣籤籥籬籮籲米籽粄粉粑粒粕粗粘粟粢粥粧粨粮粱粲粳粵粹粼粽精粿糅糊糌糕糖糗糙糜糞糟糠糢糧糬糯糰糴糶糸系糾紀紂約紅紆紇紈紉紊紋納紐紓純紕紗紘紙級紛紜素紡索紫紬紮累細紲紳紹紺紼絀終絃組絆結絕絛絜絝絞絡絢絣給絨絪絮統絲絳絹綁綉綏綑經綜綝綞綠綢綣綦綪綫綬維綮綰綱網綴綵綸綹綺綻綽綾綿緁緇緊緋緒緗緘緙線緝緞締緡緣編緩緬緯緲練緹緻縈縉縊縐縑縕縛縝縞縟縢縣縫縮縯縱縲縴縵縷縹總績繁繃繅繆繇繈繐繒織繕繖繙繚繞繡繩繪繫繭繰繳繹繻繼繽繾纂纈續纍纏纓纔纖纘纛纜缶缸缺缽罄罅罈罌罍罐网罔罕罟罡罣罩罪罫置罰署罵罷罹羅羆羈羊羋羌美羑羔羚羞羡羣群羥羧羨義羯羰羲羶羸羹羽羿翁翃翅翊翌翎習翔翕翟翠翡翦翩翫翬翮翰翱翳翹翻翼翾耀老考耄者耆耋而耍耐耑耒耕耗耘耙耜耦耨耳耶耽耿聆聊聒聖聘聚聞聯聰聱聲聳聵聶職聽聾聿肄肅肆肇肉肋肌肏肓肖肘肚肛肝股肢肥肩肪肫肯肱育肴肺肽胃胄胇背胎胖胗胚胛胜胝胞胡胤胥胭胯胰胱胳胴胸胺胼能脂脅脆脇脈脊脖脘脚脛脣脩脫脯脰脹脾腆腈腊腋腌腎腐腑腓腔腕腥腦腩腫腮腰腱腳腴腸腹腺腿膀膂膈膊膏膕膘膚膛膜膝膠膨膩膳膺膻膽膾膿臀臂臃臆臉臊臍臏臘臚臟臠臢臣臥臧臨自臬臭至致臺臻臼臾舀舂舅與興舉舊舌舍舐舒舔舖舘舛舜舞舟舢舨航舫般舲舳舵舶舷船舺艇艉艋艏艘艙艦艫艮良艱色艷艸艾艿芃芊芋芍芎芒芘芙芛芝芟芠芡芣芥芩芪芫芬芭芮芯芰花芳芷芸芹芻芽芾苑苒苓苔苗苙苛苜苞苟苡苣若苦苧苫苯英苳苷苹苺苾茀茁茂范茄茅茆茉茗茜茨茫茬茭茯茱茲茴茵茶茸茹茼茿荀荃荇草荊荏荐荑荒荔荖荳荷荸荺荻荼荽莅莆莉莊莎莒莓莖莘莙莛莞莠莢莧莨莩莪莫莯莽莿菀菁菅菇菈菉菊菌菏菓菔菖菘菜菟菠菡菩菫華菰菱菲菴菸菽萁萃萄萇萊萋萌萍萎萓萘萣萩萬萱萲萵萸萼落葆葇葉葑葒著葚葛葡董葦葩葫葬葭葯葱葳葵葶葷葺蒂蒍蒐蒓蒔蒙蒜蒝蒞蒟蒡蒨蒯蒲蒴蒸蒹蒺蒻蒼蒽蒿蓀蓁蓄蓆蓉蓊蓋蓍蓑蓓蓖蓪蓬蓮蓴蓼蓽蓿蔆蔑蔓蔔蔗蔘蔚蔡蔣蔥蔦蔫蔬蔭蔴蔻蔽蕁蕃蕈蕉蕊蕎蕓蕙蕞蕣蕤蕥蕨蕩蕪蕭蕾薀薄薆薇薈薊薌薏薐薑薔薙薛薜薤薦薨薩薪薯薰薳薷薹薺薾藉藍藏藐藕藜藝藤藥藩藪藷藹藺藻藿蘄蘅蘆蘇蘊蘋蘐蘑蘗蘚蘢蘩蘭蘸蘿虎虐虔處虛虜虞號虢虧虱虹蚊蚌蚓蚣蚤蚪蚯蛀蛇蛉蛋蛐蛔蛙蛛蛞蛟蛤蛭蛸蛹蛻蛾蜀蜂蜃蜆蜇蜈蜉蜊蜍蜒蜓蜘蜚蜜蜡蜢蜥蜩蜴蜷蜻蜿蝌蝎蝓蝕蝗蝙蝟蝠蝣蝦蝨蝮蝴蝶蝸螂螃螅螈融螞螟螢螫螭螯螳螺螻螽蟀蟄蟆蟈蟋蟎蟑蟒蟠蟥蟬蟯蟲蟳蟹蟻蟾蠅蠆蠊蠍蠑蠓蠔蠕蠖蠟蠡蠢蠣蠱蠲蠵蠶蠹蠻血衊行衍衎術衖街衙衛衝衞衡衢衣表衩衫衰衲衷衹衽衾衿袁袂袈袋袍袒袓袖袞袤袪被袱裁裂裊裎裏裒裔裕裘裙補裝裟裡裨裱裳裴裸裹製褂複褊褐褒褓褔褕褘褙褚褡褥褪褫褲褶褸褻襁襄襖襞襟襠襤襦襪襬襯襲西要覃覆覈見規覓視覡覦親覬覲覷覺覽覿觀角觔觚解觥触觴觸言訂訃訇計訊訌討訏訐訓訕訖託記訛訝訟訢訣訥訪設許訴訶診註証訾詁詅詆詈詎詐詒詔評詛詞詠詡詢詣試詨詩詫詬詭詮詰話該詳詹詼誅誆誇誌認誑誒誓誕誘誚語誠誡誣誤誥誦誧誨說誰課誹誼誾調諂諄談諉請諍諏諒論諗諛諜諠諡諢諤諦諧諪諫諭諮諱諳諴諶諷諸諺諼諾謀謁謂謄謅謊謎謐謔謖謗謙謚講謝謠謦謨謫謬謳謹謾譁證譎譏譓譔識譙譚譜譟警譫譬譭譯議譴護譽譿讀變讌讎讒讓讖讚讜讞谷谿豁豆豈豉豊豌豎豐豑豔豕豚象豢豪豫豬豳豸豹豺貂貅貉貊貌貍貓貔貘貝貞負財貢貧貨販貪貫責貯貲貳貴貶買貸貺費貼貽貿賀賁賂賃賄賅資賈賊賑賒賓賜賞賠賡賢賣賤賦質賬賭賴賸賺賻購賽賾贄贅贇贈贊贍贏贓贔贖贗贛赤赦赧赫赭赮走赳赴赶起趁超越趕趖趙趟趣趨趯足趴趺趾跆跋跌跎跑跖跚跛距跟跡跤跨跩跪跫路跳跺跼踉踊踏踐踝踞踟踢踩踪踫踭踮踰踱踴踵踹踽蹂蹄蹇蹈蹉蹊蹋蹌蹓蹕蹙蹚蹟蹠蹣蹤蹦蹧蹩蹬蹭蹲蹴蹶蹺蹼躁躂躅躇躉躊躋躍躑躓躕躡躥躪身躬躲躺軀車軋軌軍軏軒軔軛軟軫軸軻軼軾較載輊輒輓輔輕輛輜輝輟輦輩輪輯輳輸輻輾輿轂轄轅轆轉轍轎轔轟轡轤辛辜辟辣辦辨辭辮辯辰辱農辳辵迂迄迅迆迎近迓返迢迤迥迦迨迪迫迭述迴迷迸迺追退送逃逄逅逆逍透逐逑途逕逖逗這通逛逝逞速造逡逢連逤逭逮週進逵逶逸逼逾遁遂遇遊運遍過遏遐遑道達違遘遙遛遜遝遞遠遢遣遨適遭遮遯遲遴遵遶遷選遺遼遽避邀邁邂邃還邇邈邊邋邏邐邑邕邠邡邢那邦邨邪邯邰邱邴邵邶邸郁郃郅郇郊郎郗郜郝郡郢郤部郭郵都郾郿鄂鄉鄒鄔鄖鄙鄞鄢鄧鄭鄰鄱鄲鄴鄹鄺酆酈酉酊酋酌配酎酐酒酗酚酞酢酣酥酩酪酬酮酯酵酶酷酸酹醂醃醇醉醋醍醐醒醚醛醜醞醣醫醬醮醯醱醴醺釀釁釆采釉釋里重野量釐金釔釗釘釙釜針釣釤釦釧釩釭釵釷釹鈁鈅鈇鈉鈊鈍鈎鈐鈑鈔鈕鈜鈞鈣鈤鈦鈮鈱鈴鈵鈷鈸鈹鈺鈽鈾鈿鉀鉅鉈鉉鉋鉌鉍鉎鉑鉗鉚鉛鉝鉞鉤鉦鉬鉯鉷鉸鉻鉼銀銃銅銍銑銓銖銘銚銜銣銥銦銧銨銪銫銬銲銳銷銹銻銼鋁鋃鋅鋆鋇鋊鋌鋏鋐鋑鋒鋕鋗鋙鋤鋦鋪鋮鋯鋰鋸鋼錂錄錆錇錏錐錒錕錘錙錚錝錞錠錡錢錤錥錦錨錩錪錫錮錯錱錳錵錶錸錼鍇鍈鍊鍋鍌鍍鍏鍔鍗鍘鍚鍛鍠鍥鍬鍰鍱鍵鍶鍹鍺鍼鍾鎂鎊鎌鎏鎔鎖鎗鎘鎚鎛鎡鎢鎣鎧鎩鎬鎮鎰鎳鎵鏃鏄鏇鏈鏌鏍鏑鏖鏗鏘鏜鏝鏞鏟鏡鏢鏤鏨鏵鏸鏹鏽鐃鐈鐏鐐鐘鐙鐠鐤鐧鐫鐮鐲鐳鐵鐶鐸鐺鐽鐿鑀鑄鑊鑌鑑鑒鑛鑠鑣鑪鑫鑭鑰鑲鑶鑷鑼鑽鑾鑿長門閂閃閆閉開閎閏閑閒間閔閘閡関閣閤閥閨閩閭閱閶閹閻閾闆闇闈闊闋闌闍闐闓闔闕闖關闞闡闢阜阡阨阪阮阱防阻阿陀陂附陋陌降限陘陛陜陝陞陟陡院陣除陪陬陰陲陳陴陵陶陷陸陽隃隄隅隆隈隊隋隍階隔隕隗隘隙際障隧隨險隰隱隴隸隹隻隼隽雀雁雄雅集雇雉雋雌雍雎雒雕雖雙雛雜雞離難雨雩雪雯雰雱雲零雷雹電需霂霄霆震霈霉霍霎霏霑霓霖霙霜霞霤霧霪霰露霸霹霽霾靂靄靆靈靉青靖靚靛靜靝非靠靡面靦靨革靳靴靶靼鞅鞋鞍鞏鞘鞠鞣鞦鞭韁韃韆韉韋韌韓韙韜韞韡韭音韵韶韻響頁頂頃項順頇須頊頌頎預頑頒頓頗領頜頡頤頫頭頰頴頷頸頹頻顆題額顎顏顒顓顗願顛類顢顥顧顫顯顰顱顳顴風颯颱颳颶颺颼飄飆飛食飢飧飩飪飭飯飲飴飼飽飾餃餅餉養餌餐餒餓餘餚餛餞餡館餬餮餵餽餾餿饃饅饈饉饋饌饑饒饕饗饜饞首馗香馡馥馨馬馭馮馱馳馴駁駅駐駑駒駕駙駛駝駟駢駭駱駸駿騁騂騋騎騏騖騙騫騮騰騵騷騾驀驁驃驄驅驊驍驎驒驕驗驚驛驟驢驤驥驩驪驫骨骯骰骷骸骼骾髀髁髂髏髑髒髓體髕髖高髡髣髦髫髭髮髯髻鬃鬆鬈鬍鬘鬚鬟鬢鬣鬥鬧鬨鬩鬪鬮鬱鬲鬻鬼魁魂魄魅魍魎魏魑魔魘魚魟魠魩魯魴魷魽鮑鮒鮕鮟鮨鮪鮫鮭鮮鯀鯁鯈鯉鯊鯓鯔鯖鯛鯝鯡鯤鯧鯨鯪鯰鯷鯽鰂鰆鰈鰍鰓鰕鰤鰥鰭鰱鰲鰹鰻鰾鱇鱈鱉鱒鱔鱖鱗鱘鱟鱧鱲鱷鱸鱺鱻鳥鳧鳩鳳鳴鳶鴃鴆鴇鴈鴉鴒鴕鴛鴞鴟鴣鴦鴨鴴鴻鴿鵑鵜鵝鵟鵠鵡鵪鵬鵯鵰鵲鶇鶉鶘鶚鶩鶯鶴鶸鶺鶼鶿鷂鷄鷓鷗鷥鷰鷲鷳鷴鷸鷹鷺鸕鸚鸛鸝鸞鹵鹹鹼鹽鹿麂麋麒麓麗麝麟麥麩麴麵麻麼麾黃黄黌黍黎黏黐黑黔默黛黜黝點黠黥黨黯黴黷黹黽鼇鼎鼐鼓鼕鼙鼠鼬鼯鼴鼻鼾齁齊齋齒齜齟齡齣齦齧齪齬齲齷龍龎龐龔龕龘龜龠龢︙︵︶︷︸︹︺︻︼︽︾︿﹀﹁﹂﹃﹄﹇﹈！＃＄％＆（）＊＋，－．／０１２３４５６７８９：；＜＝＞？＠ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ［＼］＿ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ｛｜｝～￠￡￥𡟚𡩋𤧟𥕢𦰡𩻸')}

# Characters that only steer how the one before them is drawn: the variation selectors after an emoji's base ("❤️" is
# U+2764 U+FE0F) and the joiner between emoji. The screens have no glyph for them, so they go (app 0.4.60), from a
# text that only core.short cuts too.
STEERING = dict.fromkeys(map(ord, '︎️‍'))

# The one table of emoji and the icon that stands for each: the emoji people write in a calendar's titles and in
# names, each with an icon of the fixed set (tile_icons.GLYPHS, which every board carries; tests/test_drawn_text.py
# holds every name to it), so a text reads the same on every screen that says `text_icons`. Small and useful, not
# complete: an emoji that is not here is left out of the text. One line an icon, its emoji without their variation
# selectors.
EMOJI = {emoji: icon for icon, every in (
    ('cake-variant', '🎂🍰🧁'), ('party-popper', '🎉🎊🥳'), ('gift', '🎁'), ('star', '⭐🌟★☆'), ('creation', '✨'),
    ('airplane', '✈🛫🛬🛩'), ('car', '🚗🚙🚘🚕'), ('bus', '🚌🚍'), ('train', '🚆🚂🚄🚅🚇🚉'), ('bike', '🚲🚴'),
    ('rocket-launch', '🚀'), ('home', '🏠🏡'), ('briefcase', '💼'), ('laptop', '💻'),
    ('dog', '🐶🐕🐩'), ('cat', '🐱🐈'), ('tree', '🌲🌳🎄'), ('flower', '🌸🌹🌷🌺🌻🌼💐'), ('sprout', '🌱'), ('leaf', '🍃🍂🍁'),
    ('weather-sunny', '☀🌞'), ('weather-partly-cloudy', '⛅🌤'), ('weather-cloudy', '☁'), ('weather-rainy', '🌧☔🌦'),
    ('weather-lightning', '⛈🌩'), ('weather-snowy', '🌨⛄☃'), ('snowflake', '❄'), ('weather-night', '🌙🌛🌜'),
    ('weather-windy', '🌬💨'), ('weather-fog', '🌫'), ('lightning-bolt', '⚡'), ('fire', '🔥'), ('water', '💧💦'),
    ('thermometer', '🌡'), ('phone', '📞☎📱'), ('mailbox', '📬📫📪📭'), ('calendar', '📅📆🗓'), ('clipboard-list', '📋📝'),
    ('folder', '📁📂'), ('package', '📦'), ('bell', '🔔'), ('alarm', '⏰'), ('clock-outline', '🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛'),
    ('timer-outline', '⏱⏲⏳⌛'), ('alert-outline', '⚠'), ('alert-circle', '❗❕‼'), ('check', '✔✓'),
    ('check-circle', '✅☑'), ('close', '❌✖✕'), ('information-outline', 'ℹ'), ('plus', '➕'), ('minus', '➖'),
    ('music-note', '🎵♪'), ('music', '🎶♫'), ('guitar-acoustic', '🎸'), ('piano', '🎹'), ('microphone', '🎤'),
    ('headphones', '🎧'), ('radio', '📻'), ('television', '📺'), ('movie-open', '🎬'), ('gamepad-variant', '🎮'),
    ('palette', '🎨'), ('puzzle-outline', '🧩'), ('silverware-fork-knife', '🍽🍴🍕🍔🍝'), ('coffee-maker', '☕'),
    ('kettle', '🫖'), ('baby-carriage', '👶🍼'), ('account', '👤'), ('account-group', '👥'), ('run', '🏃'),
    ('pool', '🏊'), ('weight', '🏋'), ('bed', '🛏🛌'), ('sofa', '🛋'), ('bathtub', '🛁'), ('shower', '🚿'),
    ('toilet', '🚽'), ('door-closed', '🚪'), ('broom', '🧹'), ('trash-can', '🗑'),
    ('recycle', '♻'), ('lightbulb', '💡'), ('power-plug', '🔌'), ('battery', '🔋'), ('lock', '🔒🔐'),
    ('lock-open', '🔓'), ('shield', '🛡'), ('cog', '⚙'), ('cash', '💰💵💶💷'), ('map-marker', '📍'),
    ('eye', '👁👀'), ('sleep', '💤😴'), ('robot', '🤖'), ('wifi', '📶'),
    ('arrow-right', '→➡'), ('arrow-left', '←⬅'), ('arrow-up', '↑⬆'), ('arrow-down', '↓⬇'), ('refresh-auto', '🔄'),
    ('play', '▶'), ('pause', '⏸'), ('stop', '⏹'), ('volume-high', '🔊'), ('volume-off', '🔇'),
) for emoji in every}
# The hearts the text fonts do not carry are the one they do, which every firmware since 0.36.0 draws.
EMOJI_AS_TEXT = {heart: '❤' for heart in '🧡💛💚💙💜🖤🤍🤎💕💖💗💓💞💘💝❣'}

_FIXED_CODES = frozenset(tile_icons.GLYPHS.values())

# What the screen being served draws, for this task only: whether its firmware draws an icon that stands in a text.
# Elsewhere (the editor's lists, a screen that never said so) it does not, and the text goes without.
_in_text = contextvars.ContextVar('icons_in_text', default=False)


class drawing:
    """`with drawing(icons, in_text):` the screen these are for carries these icons of its own beside the fixed set
    (tile_icons.carrying) and, with `in_text`, draws an icon that stands in a text."""
    def __init__(self, icons, in_text=False):
        self.carrying, self.in_text, self.token = tile_icons.carrying(icons), bool(in_text), None

    def __enter__(self):
        self.carrying.__enter__()
        self.token = _in_text.set(self.in_text)

    def __exit__(self, *_):
        _in_text.reset(self.token)
        self.carrying.__exit__()


def icons_in_text():
    return _in_text.get()


def one_mu(text):
    """The Greek small letter mu (U+03BC), which Home Assistant writes in "μg/m³", as the micro sign (U+00B5) the
    screens have a glyph for. ESPHome's "µs" and most integrations already use the micro sign."""
    return str(text).replace('μ', 'µ')


def glyphs():
    """The characters the text fonts of the screen being written for carry (i18n.SCREEN), else of every screen."""
    return LEGACY_GLYPHS if i18n.legacy_screen() else GLYPHS | SCRIPT_GLYPHS.get(i18n.screen_script(), frozenset())


def as_on_glass(title):
    """A title a person typed, for the editor's preview. It goes to a screen as it was typed, so a letter of a script
    the screen does not carry is a box on the glass; the preview's fonts carry every script (web/wasm/preview_profiles.py)
    and would write it. Such a letter becomes a character no font has, of as many bytes, which is that box again."""
    lacks = frozenset().union(*SCRIPT_GLYPHS.values()) - glyphs()
    return ''.join('\u07ff' if char in lacks else char for char in title)


def carried(char):
    """Whether `char` is an icon's own character that the screen being served draws in a text: one this module wrote
    into the text before, so a text that went through `drawable` twice is the same."""
    if not icons_in_text() or not 0xF0000 <= ord(char) <= 0xFFFFD:
        return False
    code = f'{ord(char):X}'
    return code in _FIXED_CODES or code in tile_icons.own_icons().values()


def icon(emoji):
    """The character of the icon that stands for `emoji` on the screen being served, or '' where it draws none."""
    code = tile_icons.carried(EMOJI.get(emoji)) if icons_in_text() else None
    return chr(int(code, 16)) if code else ''


def drawable(text):
    """`text` with nothing in it the screen being written for cannot draw."""
    text = one_mu(text)
    known = glyphs()
    if all(char in known or char == '\n' for char in text):
        return text
    out, gap = [], False
    for char in unicodedata.normalize('NFC', text):
        if char not in known and char != '\n':
            # An emoji is its icon or goes; a letter folds to what the fonts have ("ắ" is "a", "ﬁ" is "fi", a
            # no-break space is a space); the rest goes.
            if char in EMOJI:
                char = icon(char)
            elif carried(char):
                pass
            elif char in EMOJI_AS_TEXT:
                char = EMOJI_AS_TEXT[char] if EMOJI_AS_TEXT[char] in known else ''
            else:
                folded = ''.join(c for c in unicodedata.normalize('NFKD', char) if not unicodedata.combining(c))
                char = folded if folded and all(c in known for c in folded) else ''
            if not char:
                gap = True
                continue
        # The space a character that went leaves doubled, or at the start.
        if gap and char == ' ' and (not out or out[-1] == ' '):
            continue
        gap = gap and char == ' '
        out.append(char)
    return ''.join(out).rstrip(' ') if gap else ''.join(out)


def cut(text, limit):
    """`text` in at most `limit` bytes of UTF-8 without breaking a character: an icon is four bytes, as most emoji."""
    return text.encode('utf-8')[:limit].decode('utf-8', errors='ignore')


def short(value, limit):
    """A word that goes back to Home Assistant as it was sent (an option, an effect, a source), cut to `limit` bytes."""
    return cut(one_mu(value).translate(STEERING), limit)


def words(value, limit):
    """A text that is only shown, as the screen being written for can draw it, cut to `limit` bytes."""
    return cut(drawable(value), limit)
