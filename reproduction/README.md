# 微短剧数据与分析复现包

对应2026年12月10日统一分类论文。包内保留全部3170条审核后记录，分类函数只读取标题与可见标签。2120条至少识别出八类之一，其余1050条仍参与完整行的分层重抽样。

## 运行

使用Python 3.12，安装`requirements.txt`所列版本，然后执行：

```text
python -m pip install -r requirements.txt
python reproduce.py --verify
```

程序从包内输入重新分类，计算八类指标、调查内部与平台两项秩相关、全部精确排列p值、Holm校正、八项逐类诊断、20000次分层整行重抽样和六次逐日留一。结果写入`outputs/`，`--verify`逐项对照`reference/`中的9份数表，并写出`outputs/复现核验.json`。

默认种子20261210；按发布日期分层，每层抽取与原层相同数量的整行记录，不仅抽取2120条已分类记录。类别内去重、跨类别允许重复归入；同名记录按采集编号分别保留。

## 输入

| 文件 | 内容 |
|---|---|
| all_records.csv | 全部3170条结构化记录：编号、发布日期、序号、采集时间、日龄、审核标题、可见标签、展示热度（万） |
| classification_rules.json | 固定直接标签、标题辅助与排除规则，含来源和适用范围 |
| survey.csv | CSM公开题材喜欢、常看占比；按规则中的八类筛选 |
| classified_2120.csv | 与论文附录B一致的2120条已分类记录，含全部归入类别 |
| reference/ | 论文采用的分类指标与统计结果，用于核对复现值 |

CSM来源：https://www.csm.com.cn/Content/2026/08-11/20260811-01.html （核查日期2026-12-10）。平台数据来自红果2026年11月20日及22日至26日上新日历，各批均在上新七个日历日后采集并审核。本包从审核后的结构化记录开始复现，不重新运行截图采集和OCR。

## 可选图形

在Windows系统安装`requirements_figures.txt`所列依赖，完成数值复现后运行：

```text
python -m pip install -r requirements_figures.txt
python plot_figures.py
```

图形输出至`outputs/figures/`，使用系统宋体与Times New Roman。数值复现不依赖这些字体。累计热度以万为原始单位，论文除以10000转换为亿；中位数仍以万列示。

`manifest.json`记录输入、代码、依赖和参考结果的SHA-256指纹。程序仅读取本包文件，数值分析不依赖项目数据库、封面图片或个人目录。
