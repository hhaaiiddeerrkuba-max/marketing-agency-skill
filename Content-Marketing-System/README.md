# نظام كتابة المحتوى والتسويق

ثماني مهارات (Skills) لـClaude تعمل كفريق تسويق، ومعها قاعدة معرفة موثقة المصادر.

## التثبيت

من Claude Code (بعد دمج الفرع في main):

```
/plugin install content-marketing-system --marketplace hhaaiiddeerrkuba-max/marketing-agency-skill
```

### نسخة موحدة

[content-plugin](../content-plugin/skills/content-marketing-system/SKILL.md): كل الأدوار في مهارة واحدة تختار الدور حسب الطلب. ثبّت إما هذه أو المهارات الثماني من مجلد Skills، لا الاثنين، حتى لا تتنافس على الطلب نفسه.

## كيف تستعمله
اكتب طلبك بشكل عادي. لا تحتاج أن تذكر اسم المهارة.

| تريد | اكتب مثلاً |
|---|---|
| عمل كامل | «سويلي فيديو يبيع هالمنتج» أو «سوي حملة شهر» |
| خطة | «شنو أنشر هالشهر؟» |
| نص | «اكتب 3 هوكات لـ...» |
| سكربت | «حوّل هالفكرة لريلز» |
| تحليل فيديو | «ليش انتشر هذا؟» مع الرابط أو النص |
| فهم الزبائن | «يسألون عن السعر ويختفون، ليش؟» |
| نقد | «وين الضعف بهذا السكربت؟» |
| بحث أو تحقق | «هذا الرقم صحيح؟» |

كلما أعطيت معلومات حقيقية أكثر (السعر، كلام الزبائن، ما تقدر تصوره) صارت النتيجة أدق. المكان الذي فيه `[املأ]` يحتاج معلومة منك.

## المهارات

| المهارة | الدور |
|---|---|
| [cm-marketing-team](Skills/cm-marketing-team/SKILL.md) | قائد الفريق: ينسق البقية ويسلم نتيجة واحدة |
| [cm-content-strategist](Skills/cm-content-strategist/SKILL.md) | الهدف والجمهور والخطة |
| [cm-copywriter](Skills/cm-copywriter/SKILL.md) | الهوكات والنصوص الإقناعية |
| [cm-viral-researcher](Skills/cm-viral-researcher/SKILL.md) | تحليل الفيديوهات المنتشرة |
| [cm-video-scriptwriter](Skills/cm-video-scriptwriter/SKILL.md) | سكربتات الريلز والشورتس |
| [cm-marketing-psychologist](Skills/cm-marketing-psychologist/SKILL.md) | الدوافع والاعتراضات |
| [cm-content-critic](Skills/cm-content-critic/SKILL.md) | النقد والتحرير |
| [cm-marketing-researcher](Skills/cm-marketing-researcher/SKILL.md) | السوق والتحقق من المعلومات |

الثامنة، قائد الفريق، أضيفت على السبع المطلوبة لأن التعاون يحتاج من يديره ويقرر إلى أين يرجع العمل بعد النقد.

## الملفات

| الملف | المحتوى |
|---|---|
| [Final_Report.md](Final_Report.md) | ما أُنجز وما لم يُنجز |
| [Knowledge_Base/](Knowledge_Base/README.md) | 15 محوراً وعلاقاتها |
| [Conflicting_Insights.md](Conflicting_Insights.md) | 14 خلافاً بين المختصين |
| [Source_Analysis/](Source_Analysis/README.md) | المصادر وقوة كل دليل، و[تحليل المختصين](Source_Analysis/Expert_Analysis.md) |
| [Frameworks_Library.md](Frameworks_Library.md) · [Hooks_Library.md](Hooks_Library.md) · [Copywriting_Examples.md](Copywriting_Examples.md) | نماذج وأمثلة |
| [Content_Strategy.md](Content_Strategy.md) · [Marketing_Psychology.md](Marketing_Psychology.md) · [Research_Methodology.md](Research_Methodology.md) · [Quality_Control.md](Quality_Control.md) | أدلة التنفيذ |
| [Tests/](Tests/README.md) | خمسة اختبارات كاملة |

## للتطوير
بعد أي تعديل شغّل أيضاً `python3 Tools/build_all_in_one.py` لتحديث النسخة الموحدة.

عدّل ملفات المعرفة الأصلية ثم شغّل `python3 Tools/sync_references.py`. ينسخها إلى كل مهارة ويفحص الأقسام والروابط. لا تعدّل `Skills/*/references` مباشرة، عدا `team-roles.md`.
