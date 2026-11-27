# weatherQuery

当前练习是用 OpenAI Python SDK 向 DeepSeek API 发送一条消息并打印回复。

## 环境准备

在项目根目录激活已有的 Conda 环境，并安装依赖。

```bash
conda activate 你的环境名
python -m pip install -r requirements.txt
```

## 运行练习

在 [DeepSeek 开放平台](https://platform.deepseek.com/) 创建 API Key，再在本地终端设置 `DEEPSEEK_API_KEY` 和 `DEEPSEEK_MODEL`。

```bash
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
export DEEPSEEK_MODEL="deepseek-flash"
python main.py
```

完成 `main.py` 中的模型请求练习后，终端应打印一条非空的模型回复。
