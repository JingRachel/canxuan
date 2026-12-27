# 参玄 · canxuan

给出生时间，排出可复算的八字盘和紫微斗数盘，给出带条件的大白话解读，再结合现实处境讨论。

**版本 0.9（试用版）。** 排盘可复算，解读有条件。传统命理的现实预测效度尚未得到验证。

A research-minded AI skill for BaZi (Four Pillars) and Zi Wei Dou Shu: reproducible chart calculation, conditional plain-language readings, and explicit uncertainty. Version 0.9, preview. No predictive validity is claimed. The skill and its output are mainly in Chinese.

## 能做什么

| 功能 | 状态 |
|---|---|
| 八字排盘：公历、农历、时间段、手填柱位 | 可用 |
| 八字解读：格局、扶抑、调候；白话、古典、核验三种文风 | 可用 |
| 大运、流年、流月、流日 | 可用 |
| 节气交界、子时换日、平太阳时与真太阳时对照 | 可用 |
| 夏令时出生：钟表时间与标准时间两种盘并列 | 实用版可用；速读只作提示，紫微两盘并列，其他脚本未提示 |
| 现实映射：先列多种可能，再问背景，保留反例 | 可用 |
| 紫微斗数（三合派通行排法） | 试用：本命盘（主星、辅星煞星、四化、庙旺）、大限、小限、流年；性情、工作、钱、外出、感情、心情的解读和提问；部分宫位附《紫微斗数全书》原文，只在盘上条件对得上时显示；出生地太阳时不同时并列对照盘 |
| “准不准”与现实问题 | 说明哪部分能核对、哪部分是解读；附少量现实研究（多数只读了摘要），与星盘分开 |
| 七政四余 | 试验：排盘、庙旺、照宫、化曜、大限小限，十二宫引《星学大成》原文；用虚构生日和一个排盘网站对照过一次 |
| 梅花易数 | 试验：按时间或指定卦起卦，互卦、变卦、体用生克，附《周易》卦爻辞 |
| 西方本命位置与相位 | 实验功能，没有成套解读 |
| 不知道时辰 | 按三柱或时段看，时柱不下定论 |

不做：灾病、死亡、婚期、收入一类的断言；人格打分；用个人经历反选命盘。同一颗星的性情描述相近，多数盘对不上更细的原文，不能当作“看得很准”。

## 安装

目前只支持 macOS，需要 Python 3.9+。出生地限北京时间、香港、澳门、台北、东京、首尔、新加坡、吉隆坡、纽约、芝加哥、洛杉矶、多伦多、温哥华、伦敦、巴黎、悉尼，夏令时照常处理。在 Claude Code 里使用时，把 `canxuan` 目录复制到个人技能目录：

```bash
mkdir -p ~/.claude/skills && cp -R canxuan ~/.claude/skills/
```

安装依赖（需要联网）。建议用虚拟环境：

```bash
python3 -m venv ~/.claude/skills/canxuan/.venv
```

```bash
~/.claude/skills/canxuan/.venv/bin/python -m pip install -r ~/.claude/skills/canxuan/requirements.txt
```

运行脚本时使用这个环境里的 Python。然后在新会话里直接说：

> 帮我看八字，公历 2000 年 2 月 7 日 20:05，上海。

无需提供姓名、经历或性别。

## 直接运行脚本

在技能目录执行。以下为合成数据。

```bash
printf '%s\n' '{"local":"2000-02-07T20:05","zone":"Asia/Shanghai"}' | .venv/bin/python -B scripts/bazi_practical.py --school 并读 --style 白话 --year 2026
```

其他入口和参数见 [SKILL.md](canxuan/SKILL.md) 与 [实用版指南](canxuan/references/practical_v1.md)。

## 验证

在仓库根目录用装好依赖的 Python 运行：

```bash
~/.claude/skills/canxuan/.venv/bin/python -B -m unittest discover -s tests
```

公开测试覆盖基础历法、时间输入、夏令时和紫微解读，检查实现行为，不检验预测。更大范围的开发测试和评审材料未随仓库发布。只支持 macOS，开发时用 Python 3.9。Windows 和 Linux 不在支持范围。

## 已知限制

- 全局强弱、定格、用神不作自动裁决。
- 近似黄经和太阳时不是秒级精度。
- 古籍引文多据网页转录或影印检索，未逐条校对原刻。
- 尚未做独立盲评和他人试用。

## 后续计划

紫微按性情区分时辰（暂缓研究：古籍里没找到足够的区分句）、紫微其余宫位的原文、七政四余的取法比较与更多对照、固定的判断规则、预注册盲测。尚无时间表。

## 隐私

脚本从标准输入读取数据，不联网，不保存输入。对话内容本身由你使用的 AI 服务处理；在 Claude Code 里运行脚本时，出生信息会出现在会话的命令记录中。

## 许可与来源

项目代码和自写文档采用 [MIT 许可证](LICENSE)。引用的古籍、网页和第三方软件仍适用各自的权利与许可。古籍原文录自维基文库《紫微斗數全書》；紫微庙旺表取自 [iztro](https://github.com/SylarLong/iztro)（MIT，版权声明随数据文件保留）。基础计算的出处见 [SOURCES.md](SOURCES.md)，解读规则的出处见 `canxuan/references/`。

本项目仅供学习和研究，不能替代医疗、法律、财务或其他专业判断。
