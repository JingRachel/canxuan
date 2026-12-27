# Sources and method boundaries · 资料来源与方法边界

本文件记录基础计算核心的出处、代码对应与证据限制。解读规则的出处分别记在 canxuan/references/ 各文件中。链接是查核入口，不随仓库再分发原始网页、图像、影印书页或第三方软件。
This register maps the core computations to references and explains what those references do not establish. It links to, rather than redistributes, source publications and third-party software.

**复核日期 / Reference check:** 2026-12-26

| 模块 / Module | 资料 / Reference | 对应内容及限制 / Mapping and limits |
|---|---|---|
| `pillars.py` | 香港天文台（HKO）, [天干和地支](https://www.hko.gov.hk/sc/gts/time/stemsandbranches.htm)，表四、五 | 年干推月干、日干推时干；由已知条件查表，不选择换年或换日法。Stem lookup from resolved inputs; no boundary convention selected. |
| `calendar_core.py` | HKO, [2024 年 2 月月历](https://www.hko.gov.hk/en/gts/astron2024/files/2024cal02.pdf) | 用 2024-02-10 的甲辰日锚定六十日循环；2024-02-04 16:27 香港时间作为立春测试点。Calendar anchor and a solar-term regression reference, not a complete historical calendar. |
| `calendar_core.py`, `solar_clocks.py` | U.S. Naval Observatory (USNO), [Computing Approximate Solar Coordinates](https://aa.usno.navy.mil/faq/sun_approx), [The Equation of Time](https://aa.usno.navy.mil/faq/eqtime) | 按公布的数学公式实现近似黄经、赤经、均时差。UTC 近似 UT1；实作输出位数不代表精度。Approximate numerical calculation; displayed precision is not accuracy. |
| `calendar_core.py`, `bazi_compare.py` | HKO, [二十四节气](https://www.hko.gov.hk/sc/gts/time/24solarterms.htm), [農曆年的干支交替](https://www.hko.gov.hk/tc/forecaster_blog/fb_20180215.htm) | 太阳黄经区间与农历年、立春换年之间的定义区别。Solar-term sectors and conditional year/month boundaries, not an endorsement of a single BaZi school. |
| `calendar_core.py` | R. Fitzpatrick, *A Modern Almagest*, [Signs of the Zodiac](https://farside.ph.utexas.edu/books/Syntaxis/Almagest/node13.html), [PDF](https://farside.ph.utexas.edu/books/Syntaxis/Almagest.pdf#page=20) | 回归黄道十二等分，非实际星座边界。The equal 30-degree zodiac sectors are not the physical constellation boundaries. The HTML reference was checked by indexed text; the PDF is an alternate locator. |
| `bazi_compare.py`, `time_window.py` | 吴宝一，《決勝人生，從認識八字開始》，第三章，印刷页 63，[出版社试读](https://www.pressstore.com.tw/freereading/9789865780319.pdf#page=17) | 具名著作中的连续早晚子时推时例，核对五组日干；不把该条件视为所有流派共识。A particular published hour-stem convention, not a universal interpretation. |
| `calendar_core.py`, `time_window.py` | Python, [zoneinfo documentation](https://docs.python.org/3/library/zoneinfo.html) | 使用标准库 IANA 时区和 fold 表达重复钟点；无时区数据时不猜测。Uses the local IANA database; no claim of complete historical accuracy. |
| `tests/test_core.py` | USNO, [2024 seasons](https://aa.usno.navy.mil/calculated/seasons?dst=false&submit=Get+Data&tz=0&tz_label=true&tz_sign=0&year=2024) | 2024 年四个分至时刻回归；与算法同机构，不计为独立来源。Four seasonal test instants; not independent of the algorithm's institutional source. |
| `input_guard.py`, `tests/test_release_cli.py` | 项目输入约定 / Project input contract | 拒绝重复字段及无效输入，合成例验证错误路径；不构成完整安全审计。Synthetic CLI validation; not a comprehensive security audit. |

## 计算边界 / Computational boundaries

- 时间输入为当地公历 1901–2099 年，区间接口允许以 2100-01-01 00:00 为不包含的终点。缺失时间不代填。 / Local Gregorian input years are 1901–2099, with 2100-01-01 00:00 allowed only as an exclusive interval end. Missing times are not inferred.
- 黄经分界保护范围 0.05°，太阳时的午夜与时辰边界保护范围 60 秒；均为本项目试验参数，不是误差上界。 / The 0.05° angular guard and 60-second solar-clock guard are project-defined margins, not guaranteed error bounds.
- 逐秒枚举指钟表输入的采样间隔，不代表交节、天文量或历史时制具有秒级真实精度。 / One-second enumeration is the input sampling resolution, not a claim of second-level accuracy.
- 日界与时制取法保留所实现的具体条件，不覆盖全部流派。 / Only the implemented conventions are compared; the set is not exhaustive.
- 公开测试验证实现行为，不检验现实命理预测效度。 / Public regression tests do not establish real-world predictive validity.

## 权利与溯源 / Rights and provenance

第三方资料仍归其各自权利人；本仓库拟发布的是项目代码、合成测试和自行编写的文档，不包含第三方原始书页、原始数据集或软件包。数学常数、计算公式和历法对应关系在此用于实现与对照。引用不代表来源机构认可本项目。项目代码和自写文档采用 MIT 许可证（见 LICENSE），该许可不覆盖第三方资料。

Third-party material remains subject to its applicable rights. This project contains project code, synthetic test cases and project-authored documentation, rather than copies of source pages or external packages. References do not imply endorsement. Project code and original documentation are MIT-licensed; the license does not cover third-party material.
