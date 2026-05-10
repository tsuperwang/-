import requests
import json
from datetime import datetime


class DeepSeekChat:
    def __init__(self, api_key, max_history=20):
        """
        初始化DeepSeek对话机器人

        :param api_key: API密钥
        :param max_history: 最大保存的对话轮数（默认20轮）
        """
        self.api_key = api_key
        self.url = "https://api.deepseek.com/chat/completions"
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        self.messages_history = []
        self.max_history = max_history

    def add_message(self, role, content):
        """添加消息到历史"""
        self.messages_history.append({"role": role, "content": content})
        # 如果历史过长，删除最早的消息（保留系统提示词）
        if len(self.messages_history) > self.max_history * 2:
            self.messages_history = self.messages_history[-self.max_history * 2:]

    def get_response(self, user_input):
        """获取AI回复"""
        # 添加用户消息
        self.add_message("user", user_input)

        # 准备请求
        data = {
            "model": "deepseek-chat",
            "messages": self.messages_history,
            "stream": False,
            "temperature": 0.7,  # 控制创造性（0-1）
            "max_tokens": 2000  # 最大回复长度
        }

        try:
            response = requests.post(self.url, headers=self.headers, json=data, timeout=30)

            if response.status_code == 200:
                result = response.json()
                reply = result['choices'][0]['message']['content']

                # 添加AI回复到历史
                self.add_message("assistant", reply)

                # 显示token使用情况（可选）
                usage = result.get('usage', {})
                # print(f"\n📊 [Token使用: 输入{usage.get('prompt_tokens', 0)} | "
                #       f"输出{usage.get('completion_tokens', 0)} | "
                #       f"总计{usage.get('total_tokens', 0)}]")

                return reply
            else:
                return f"❌ API错误: {response.status_code}\n{response.text}"

        except requests.exceptions.Timeout:
            return "⏰ 请求超时，请重试"
        except requests.exceptions.ConnectionError:
            return "🌐 网络连接错误，请检查网络"
        except Exception as e:
            return f"⚠️ 发生错误: {str(e)}"

    def clear_history(self):
        """清空对话历史"""
        self.messages_history = []
        print("✅ 对话历史已清空")

    def save_history(self, filename=None):
        """保存对话历史到文件"""
        if not filename:
            filename = f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.messages_history, f, ensure_ascii=False, indent=2)
        print(f"💾 对话历史已保存到: {filename}")

    def show_history(self):
        """显示对话历史"""
        if not self.messages_history:
            print("📝 暂无对话历史")
            return

        print("\n" + "=" * 50)
        print("📝 对话历史记录")
        print("=" * 50)
        for i, msg in enumerate(self.messages_history, 1):
            role = "👤 用户" if msg['role'] == 'user' else "🤖 AI"
            print(f"{i}. {role}: {msg['content'][:100]}{'...' if len(msg['content']) > 100 else ''}")
        print("=" * 50 + "\n")

def initreply():
    global chat,api_key
    api_key = "sk-7e6bfcbbce584964a5c4f52dc6e37daf"
    chat = DeepSeekChat(api_key)
    user_input =input("请输入本次对话提示词：")
    reply = chat.get_response(user_input)
    print(reply)
# 主程序
def getreply(input:str):
    reply = chat.get_response(input)
    return reply


