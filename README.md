# 智能题库系统 (Smart Quiz System)

基于多模态大模型的智能题库练习工具。支持从 PDF、Word、图片、文本等多种格式
导入包含题目、答案、解析的文件，由多模态大模型完成识别与结构化排版一体化处理，
自动整理入库，供用户进行练习与考试。

## ✨ 功能特性

- **多格式导入**：PDF / Word (docx) / 图片 (png/jpg) / 纯文本 (txt)
- **多模态识别排版一体化**：调用多模态大模型，直接将扫描页、图片中的题目
  识别并整理为结构化的题目、选项、答案、解析，无需人工排版
- **用户自配置**：支持自定义多模态大模型 API 与在线搜题 API
- **两种练习模式**：
  - 练习模式：即时显示答案与解析
  - 考试模式：限时作答、自动评分
- **错题收藏与学习统计**
- **题目纠错**：对识别排版有误的题目可手动校正

## 🛠 技术栈

Python · PyQt5 · PyMuPDF · 多模态大模型 API

## 📁 项目结构

```
core/      核心接口、插件注册中心、异常定义
infra/     基础设施：缓存、日志、失败重试、异步任务、安全校验
plugins/   可插拔插件：
             - 文件提取器（PDF / DOCX / TXT）
             - 多模态识别引擎
             - 题目解析器
services/   导入服务、统计服务
ui/        PyQt5 界面层
```

> 架构采用分层 + 插件化设计，文件提取器、识别引擎、解析器均通过统一接口
> 注册到插件中心，遵循开闭原则，便于后续扩展。

## 🚀 安装与运行

```bash
git clone https://github.com/linglingsi00/smart-quiz-system.git
cd smart-quiz-system
pip install -r requirements.txt
python main.py
```
## 🏫 主界面截图

![img.png](img.png)

## ⚙️ 配置

首次启动后，在「设置」中填入你的多模态大模型 API（Base URL、API Key、模型名）
以及可选的在线搜题 API。配置保存在本地 `data/ai_config.json`，不会上传到仓库。

可参考 `data/ai_config.example.json` 了解配置格式。

## 📌 开发计划

- [ ] 打包为 Windows 桌面应用（exe）
- [ ] 更多题型支持与导出功能
- [ ] ai校正题目
- [ ] 识别排版准确率持续优化

## 📄 许可证

[MIT](LICENSE)