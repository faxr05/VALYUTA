import asyncio
import logging
import sys
import re
from datetime import datetime
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

# --- KONFIGURATSIYA ---
TOKEN = os.getenv("BOT_TOKEN")

dp = Dispatcher()

# --- API BILAN ISHLASH ---
async def get_all_data():
    url = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status == 200:
                return await response.json()
            return None

# --- KLAVIATURA ---
def main_menu():
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="💵 Kurslarni ko'rish", callback_data="show_rates"))
    builder.row(types.InlineKeyboardButton(text="🔄 Konvertor (Yordam)", callback_data="help_conv"))
    builder.row(types.InlineKeyboardButton(text="🔄 Yangilash", callback_data="show_rates"))
    return builder.as_markup()

# --- HANDLERLAR ---
@dp.message(CommandStart())
async def command_start_handler(message: types.Message):
    await message.answer(
        f"Assalomu alaykum, {message.from_user.full_name}!\n\n"
        "Men Markaziy bank kurslari asosida ishlaydigan valyuta botiman.",
        reply_markup=main_menu()
    )

# 1. Kurslarni ko'rsatish (Siz so'ragan qism)
@dp.callback_query(F.data == "show_rates")
async def show_rates(call: types.CallbackQuery):
    data = await get_all_data()
    if not data:
        await call.answer("Ma'lumot olishda xatolik!")
        return

    rates = {item['Ccy']: item for item in data}
    text = f"📅 *Bugungi kurslar ({datetime.now().strftime('%d.%m.%Y')}):*\n\n"
    
    for ccy in ['USD', 'EUR', 'RUB', 'KZT']:
        item = rates.get(ccy)
        if item:
            diff = "📈" if float(item['Diff']) > 0 else "📉"
            text += f"1 {item['Ccy']} = *{item['Rate']} so'm* ({diff} {item['Diff']})\n"
    
    await call.message.edit_text(text, reply_markup=main_menu(), parse_mode="Markdown")

# 2. Konvertor qo'llanmasi
@dp.callback_query(F.data == "help_conv")
async def help_converter(call: types.CallbackQuery):
    help_text = (
        "🔄 **Konvertor qanday ishlaydi?**\n\n"
        "Menga summa va yo'nalishni yozib yuboring:\n"
        "• `100 usd-uzs` (Dollarni so'mga)\n"
        "• `500000 uzs-usd` (So'mni dollarga)\n"
        "• `100 usd-rub` (Dollarni rublga)\n\n"
        "Eng ko'p ishlatiladigan kodlar: `USD`, `EUR`, `UZS`, `RUB`, `KZT`, `TRY`."
    )
    await call.message.edit_text(help_text, reply_markup=main_menu(), parse_mode="Markdown")

# 3. Universal Konvertatsiya mantiqi
@dp.message()
async def universal_converter(message: types.Message):
    # Format: "100 usd-uzs"
    match = re.match(r"(\d+(\.\d+)?)\s*([a-zA-Z]{3})[- ]?([a-zA-Z]{3})", message.text.lower())
    
    if not match:
        await message.answer("⚠️ Format noto'g'ri. Misol: `100 usd-uzs`", reply_markup=main_menu())
        return

    amount = float(match.group(1))
    from_ccy = match.group(3).upper()
    to_ccy = match.group(4).upper()

    data = await get_all_data()
    rates = {item['Ccy']: float(item['Rate']) for item in data}
    rates['UZS'] = 1.0

    if from_ccy not in rates or to_ccy not in rates:
        await message.answer(f"❌ `{from_ccy}` yoki `{to_ccy}` topilmadi.")
        return

    # Hisoblash
    res = (amount * rates[from_ccy]) / rates[to_ccy]

    await message.reply(
        f"✅ **Natija:**\n"
        f"{amount:,.2f} {from_ccy} = *{res:,.2f} {to_ccy}*",
        parse_mode="Markdown"
    )

# --- ISHGA TUSHIRISH ---
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
