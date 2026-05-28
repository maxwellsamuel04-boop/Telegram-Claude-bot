#!/usr/bin/env python3
"""
Telegram Bot powered by Claude AI
Provides intelligent responses, code help, and analysis
"""

import os
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)
import anthropic

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize Anthropic client
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Conversation states
CHATTING = 1

# Store conversation history per user
user_conversations = {}
MAX_HISTORY = 10  # Keep last 10 messages


class TelegramClaudeBot:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set")

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command"""
        user_id = update.effective_user.id
        user_conversations[user_id] = []
        
        welcome_message = """
👋 Welcome to Claude AI Bot!

I'm powered by Claude, Anthropic's AI assistant. I can help you with:
• 📝 Writing and content creation
• 💻 Code debugging and explanations
• 📊 Data analysis and questions
• 🎯 General knowledge and advice
• 🏀 Sports analysis and predictions

Commands:
/start - Show this message
/clear - Clear conversation history
/help - Get command help
/code - Get code-specific help mode
/sports - Get sports analysis mode

Just type your message or question anytime!
        """
        await update.message.reply_text(welcome_message)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command"""
        help_text = """
📚 Available Commands:

/start - Welcome message
/clear - Clear your chat history
/help - Show this message
/code - Enable code help mode
/sports - Enable sports analysis mode
/stats - Show conversation stats

💡 Tips:
• Ask questions naturally
• Include context for better answers
• Use /clear to reset if needed
• Your conversation is private
        """
        await update.message.reply_text(help_text)

    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Clear conversation history"""
        user_id = update.effective_user.id
        user_conversations[user_id] = []
        await update.message.reply_text("✅ Conversation history cleared!")

    async def code_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Enable code help mode"""
        user_id = update.effective_user.id
        if user_id not in user_conversations:
            user_conversations[user_id] = []
        
        system_prompt = "You are an expert programmer. Help with code debugging, explanations, and best practices. Provide clear, concise code examples."
        user_conversations[user_id].append({
            "role": "user",
            "content": f"[SYSTEM: {system_prompt}]"
        })
        await update.message.reply_text(
            "🔧 Code Help Mode Enabled\n\nI'm ready to help with:\n"
            "• Debugging code\n"
            "• Explaining programming concepts\n"
            "• Code reviews\n"
            "• Best practices\n\n"
            "Share your code or question!"
        )

    async def sports_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Enable sports analysis mode"""
        user_id = update.effective_user.id
        if user_id not in user_conversations:
            user_conversations[user_id] = []
        
        system_prompt = "You are a sports analyst. Provide analysis on sports teams, players, games, and predictions based on statistics and trends."
        user_conversations[user_id].append({
            "role": "user",
            "content": f"[SYSTEM: {system_prompt}]"
        })
        await update.message.reply_text(
            "🏀 Sports Analysis Mode Enabled\n\n"
            "I can help with:\n"
            "• Team and player analysis\n"
            "• Game predictions\n"
            "• Sports statistics\n"
            "• Performance trends\n\n"
            "What would you like to know?"
        )

    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Show conversation statistics"""
        user_id = update.effective_user.id
        history = user_conversations.get(user_id, [])
        
        user_messages = sum(1 for msg in history if msg.get("role") == "user")
        assistant_messages = sum(1 for msg in history if msg.get("role") == "assistant")
        
        stats_text = f"""
📊 Conversation Statistics

Messages sent: {user_messages}
Responses received: {assistant_messages}
History size: {len(history)} messages

Use /clear to reset conversation.
        """
        await update.message.reply_text(stats_text)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle regular messages - process with Claude"""
        user_id = update.effective_user.id
        user_message = update.message.text
        
        # Initialize conversation history if needed
        if user_id not in user_conversations:
            user_conversations[user_id] = []
        
        # Show typing indicator
        await update.message.chat.send_action("typing")
        
        try:
            # Add user message to history
            user_conversations[user_id].append({
                "role": "user",
                "content": user_message
            })
            
            # Keep history manageable
            if len(user_conversations[user_id]) > MAX_HISTORY * 2:
                user_conversations[user_id] = user_conversations[user_id][-MAX_HISTORY:]
            
            # Get response from Claude
            response = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                system="You are a helpful Telegram bot powered by Claude. Provide clear, concise, and helpful responses. Keep responses under 4000 characters for Telegram compatibility. Use emoji to make responses engaging.",
                messages=user_conversations[user_id]
            )
            
            assistant_message = response.content[0].text
            
            # Add assistant response to history
            user_conversations[user_id].append({
                "role": "assistant",
                "content": assistant_message
            })
            
            # Split long messages if needed (Telegram limit is 4096 chars)
            if len(assistant_message) > 4000:
                # Split by paragraphs
                paragraphs = assistant_message.split('\n\n')
                current_message = ""
                
                for para in paragraphs:
                    if len(current_message) + len(para) > 4000:
                        if current_message:
                            await update.message.reply_text(current_message)
                        current_message = para
                    else:
                        current_message += ('\n\n' if current_message else '') + para
                
                if current_message:
                    await update.message.reply_text(current_message)
            else:
                await update.message.reply_text(assistant_message)
                
        except anthropic.APIError as e:
            logger.error(f"API error: {e}")
            await update.message.reply_text(
                f"❌ API Error: {str(e)}\n\nPlease check your API key and try again."
            )
        except Exception as e:
            logger.error(f"Error: {e}")
            await update.message.reply_text(
                f"❌ Error: {str(e)}\n\nPlease try again or use /clear to reset."
            )

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")
        if update and update.message:
            await update.message.reply_text(
                "❌ An error occurred. Please try again."
            )

    def run(self):
        """Start the bot"""
        app = Application.builder().token(self.token).build()
        
        # Add handlers
        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("clear", self.clear_command))
        app.add_handler(CommandHandler("code", self.code_command))
        app.add_handler(CommandHandler("sports", self.sports_command))
        app.add_handler(CommandHandler("stats", self.stats_command))
        
        # Message handler
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Error handler
        app.add_error_handler(self.error_handler)
        
        print("🤖 Bot is running...")
        print("Press Ctrl+C to stop")
        
        # Start bot
        app.run_polling()


if __name__ == "__main__":
    bot = TelegramClaudeBot()
    bot.run()
