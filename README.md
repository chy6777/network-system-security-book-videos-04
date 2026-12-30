# 《网络系统安全》配套视频仓库：network-system-security-book-videos-04

> **版权与免责声明**：本仓库视频内容来自高等教育出版社“云创数字教材平台”《网络系统安全》课程，版权归原作者、高等教育出版社及相关权利人所有。仅供个人学习、离线查阅与资料备份使用，**请勿商用或二次公开传播**。完整声明见 [DISCLAIMER.md](DISCLAIMER.md)，如有侵权请通过主项目 Issues 联系我们删除。

返回主项目（下载总指南、正文与脚本）：[**network-system-security-book**](https://github.com/chy6777/network-system-security-book)

- 本仓库包含原书 `assets/videos/` 下的部分视频数据，合计约 **355.96 MiB**。
- 其中切分为 `.part` 分片的大视频文件有 **2 个**；未分片直接文件有 **4 个**。
- 具体每个原文件包含哪些分片、SHA-256 与下载链接，请查阅主项目的 [`docs/VIDEOS.md`](https://github.com/chy6777/network-system-security-book/blob/main/docs/VIDEOS.md) 或本仓库的 `manifest.json`。

## 如何下载与合并本仓库中的文件？

### 方式一：只下载某一个大视频（浏览器手动下载）

1. 进入 `payload/assets/videos/`，把该视频对应的 **全部 `.part001`、`.part002` ……** 逐个点开，点击右上角 **Download raw file** 下载到同一个文件夹。
2. 用本仓库自带的 `merge_parts.py` 合并：

```bat
python merge_parts.py "你存放part文件的目录"
```

合并后的 `.mp4` 默认生成在 `.part001` 所在文件夹，自动核对 SHA-256。

### 方式二：一键下载整个本仓库并合并

点击本仓库 GitHub 页面右上角绿色 **Code → Download ZIP**，解压后在该目录运行：

```bat
python merge_parts.py payload
```
合并结果位于 `payload/assets/videos/*.mp4`。

### 方式三：只想精确下载某一个视频（自动下载分片并合并）

从主项目下载 [`download_file.py`](https://github.com/chy6777/network-system-security-book/blob/main/download_file.py)，运行：

```bat
python download_file.py --list 视频
python download_file.py "这里填视频名或关键词，例如 Kerberos"
```

## 本仓库包含的未分片视频文件

- `assets/videos/09-视频4-1-ARP欺骗攻击示例动画-视频4-1-ARP欺骗攻击示例动画.mp4`
- `assets/videos/12-视频4-4-域名欺骗攻击示例动画-视频4-4-域名欺骗攻击示例动画.mp4`
- `assets/videos/13-视频4-5-生成树欺骗攻击示例动画-视频4-5-生成树欺骗攻击示例动画.mp4`
- `assets/videos/16-视频5-2-TLS记录协议封装过程动画-视频5-2-TLS记录协议封装过程动画.mp4`

---
完整 25 个视频索引及分片直链：[主仓库 docs/VIDEOS.md](https://github.com/chy6777/network-system-security-book/blob/main/docs/VIDEOS.md)
