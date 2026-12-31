from pyrogram import filters
from pyrogram.types import Message

from AngelxMusic import nand
from AngelxMusic.core.call import Angel

welcome = 20
close = 30


@nand.on_message(filters.video_chat_started, group=welcome)
@nand.on_message(filters.video_chat_ended, group=close)
async def welcome(_, message: Message):
    await Angel.stop_stream_force(message.chat.id)
