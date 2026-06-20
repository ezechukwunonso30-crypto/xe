import os
import asyncio
import logging
import traceback
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage

# ===== LOGGING =====
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

# ===== GENERATOR IMPORTS =====
from generators.axiom_pnl import generate_image as generate_axiom
from generators.bonkbot_pnl import generate_image as generate_bonkbot

# ===== CONFIG =====
BOT_TOKEN = "8667534717:AAGm-PQcZsU7oUB_F4flZGHtEkR2lpgjxMo"
ADMIN_IDS = [1893156074]
AUTHORIZED_FILE = "authorized_users.txt"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

os.makedirs("generated_pnls", exist_ok=True)
os.makedirs("user_pfps", exist_ok=True)

if not os.path.exists(AUTHORIZED_FILE):
    with open(AUTHORIZED_FILE, "w") as f:
        for admin in ADMIN_IDS:
            f.write(f"{admin}\n")

# ===== AUTH HELPERS =====
def is_authorized(user_id: int) -> bool:
    try:
        with open(AUTHORIZED_FILE, "r") as f:
            allowed = [line.strip() for line in f if line.strip()]
        return str(user_id) in allowed
    except Exception as e:
        logging.error(f"Error checking authorization: {e}")
        return False

def add_authorized_user(user_id: int):
    try:
        with open(AUTHORIZED_FILE, "a") as f:
            f.write(f"{user_id}\n")
    except Exception as e:
        logging.error(f"Error adding authorized user: {e}")

# ===== FSM STATES =====
class Menu(StatesGroup):
    choose = State()

class AxiomForm(StatesGroup):
    token_symbol = State()
    pnl_amount = State()
    roi_percent = State()
    invested_amount = State()
    position_amount = State()

class BonkForm(StatesGroup):
    token_name = State()
    token_symbol = State()
    roi_percent = State()
    sol_profit = State()
    wallet_address = State()
    entry_mc = State()
    current_mc = State()
    duration = State()

# ===== MAIN MENU BUILDER =====
def main_menu():
    buttons = [
        [
            InlineKeyboardButton(text="Axiom", callback_data="axiom"),
            InlineKeyboardButton(text="Bonkbot", callback_data="bonkbot"),
        ],
        [
            InlineKeyboardButton(text="Photon", callback_data="photon"),
            InlineKeyboardButton(text="Trojan", callback_data="trojan"),
            InlineKeyboardButton(text="BullX", callback_data="bullx"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ===== PROFILE PHOTO FETCH =====
async def fetch_user_pfp(user_id: int) -> bytes | None:
    try:
        photos = await bot.get_user_profile_photos(user_id, limit=1)
        if not photos.photos:
            logging.debug(f"No profile photos for user {user_id}")
            return None
        file_id = photos.photos[0][-1].file_id
        file = await bot.get_file(file_id)
        pfp_file = await bot.download_file(file.file_path)
        pfp_bytes = pfp_file.read()  # Read BytesIO to get bytes
        logging.debug(f"PFP fetched for user {user_id}, size: {len(pfp_bytes)} bytes")
        return pfp_bytes
    except Exception as e:
        logging.error(f"Error fetching PFP for user {user_id}: {e}\n{traceback.format_exc()}")
        return None

# ===== /start COMMAND =====
@dp.message(Command("start"))
async def cmd_start(msg: types.Message, state: FSMContext):
    user_id = msg.from_user.id
    username = msg.from_user.username or msg.from_user.first_name
    logging.debug(f"Start command from user {user_id} (@{username})")

    if not is_authorized(user_id):
        for admin_id in ADMIN_IDS:
            approve_btn = InlineKeyboardButton(text="✅ Approve", callback_data=f"approve_{user_id}")
            deny_btn = InlineKeyboardButton(text="❌ Deny", callback_data=f"deny_{user_id}")
            markup = InlineKeyboardMarkup(inline_keyboard=[[approve_btn, deny_btn]])
            try:
                await bot.send_message(
                    admin_id,
                    f"⚠️ New access request\n\nUser: @{username}\nID: {user_id}",
                    reply_markup=markup
                )
            except Exception as e:
                logging.error(f"Error sending approval request to admin {admin_id}: {e}")
        await msg.answer("🚫 Access denied.\nYour request has been sent for approval.")
        return

    await msg.answer("Select PNL generator style:", reply_markup=main_menu())
    await state.set_state(Menu.choose)

# ===== ADMIN APPROVAL CALLBACKS =====
@dp.callback_query(lambda c: c.data.startswith("approve_") or c.data.startswith("deny_"))
async def handle_approval(callback: types.CallbackQuery):
    action, user_id_str = callback.data.split("_", 1)
    user_id = int(user_id_str)

    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Unauthorized.", show_alert=True)
        return

    if action == "approve":
        if not is_authorized(user_id):
            add_authorized_user(user_id)
            await bot.send_message(user_id, "✅ You’ve been approved! Use /start to continue.")
            await callback.message.edit_text(f"✅ Approved user ID: {user_id}")
        else:
            await callback.message.edit_text(f"⚠️ User {user_id} already authorized.")
    else:
        await bot.send_message(user_id, "🚫 Your access request was denied.")
        await callback.message.edit_text(f"❌ Denied access for user ID: {user_id}")
    await callback.answer()

# ===== MENU CALLBACKS =====
@dp.callback_query(Menu.choose)
async def on_choice(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not is_authorized(user_id):
        await callback.answer("Access denied.", show_alert=True)
        return

    choice = callback.data
    logging.debug(f"Menu choice: {choice} by user {user_id}")
    await state.update_data(generator=choice)

    if choice == "axiom":
        await state.set_state(AxiomForm.token_symbol)
        await callback.message.answer("Axiom mode selected.\n\nEnter token symbol (e.g., SOL):")
    elif choice == "bonkbot":
        await state.set_state(BonkForm.token_name)
        await callback.message.answer("Bonkbot mode selected.\n\nEnter token name (e.g., GOAL):")
    elif choice == "add_user":
        if callback.from_user.id in ADMIN_IDS:
            await callback.message.answer("Send the Telegram user ID to add:")
            await state.update_data(generator="add_user")
        else:
            await callback.answer("You are not an admin.", show_alert=True)
        return
    else:
        await callback.message.answer("That generator is not implemented yet.")
        await state.clear()

    await callback.answer()

# ===== MANUAL ADMIN ADD USER =====
@dp.message(lambda msg: msg.text and msg.text.isdigit())
async def handle_add_user(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    if data.get("generator") == "add_user":
        if msg.from_user.id not in ADMIN_IDS:
            await msg.answer("You are not an admin.")
            return
        try:
            new_id = int(msg.text.strip())
            add_authorized_user(new_id)
            await msg.answer(f"✅ Added user ID: {new_id}", reply_markup=main_menu())
        except ValueError:
            await msg.answer("⚠️ Invalid user ID format.", reply_markup=main_menu())
        await state.set_state(Menu.choose)

# ===== AXIOM FLOW =====
@dp.message(AxiomForm.token_symbol)
async def ax_token(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(token_symbol=msg.text.strip())
    await msg.answer("Enter total profit (e.g., +20 SOL):")
    await state.set_state(AxiomForm.pnl_amount)

@dp.message(AxiomForm.pnl_amount)
async def ax_pnl(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(pnl_amount=msg.text.strip())
    await msg.answer("Enter ROI (e.g., +300%):")
    await state.set_state(AxiomForm.roi_percent)

@dp.message(AxiomForm.roi_percent)
async def ax_roi(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(roi_percent=msg.text.strip())
    await msg.answer("Enter Invested amount (e.g., 3 SOL):")
    await state.set_state(AxiomForm.invested_amount)

@dp.message(AxiomForm.invested_amount)
async def ax_invested(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(invested_amount=msg.text.strip())
    await msg.answer("Enter Position (e.g., 1 SOL):")
    await state.set_state(AxiomForm.position_amount)

@dp.message(AxiomForm.position_amount)
async def ax_position(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    data = await state.get_data()
    username = msg.from_user.username or msg.from_user.first_name
    pfp_bytes = await fetch_user_pfp(msg.from_user.id)

    try:
        image_path = generate_axiom(
            symbol=data.get("token_symbol", ""),
            pnl=data.get("pnl_amount", ""),
            roi=data.get("roi_percent", ""),
            invested=data.get("invested_amount", ""),
            position=msg.text.strip(),
            username=username,
            pfp_bytes=pfp_bytes
        )
        await msg.answer_photo(FSInputFile(image_path), caption=f"✅ Generated Axiom PNL for @{username}")
    except Exception as e:
        logging.error(f"Error generating Axiom image: {e}\n{traceback.format_exc()}")
        await msg.answer(f"❌ Failed to generate Axiom PNL: {str(e)}. Check logs for details.")

    await msg.answer("Back to main menu:", reply_markup=main_menu())
    await state.set_state(Menu.choose)

# ===== BONKBOT FLOW =====
@dp.message(BonkForm.token_name)
async def bb_token_name(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(token_name=msg.text.strip())
    await msg.answer("Enter token symbol (e.g., GOAL):")
    await state.set_state(BonkForm.token_symbol)

@dp.message(BonkForm.token_symbol)
async def bb_token_symbol(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(token_symbol=msg.text.strip())
    await msg.answer("Enter ROI percent (e.g., +940.86%):")
    await state.set_state(BonkForm.roi_percent)

@dp.message(BonkForm.roi_percent)
async def bb_roi(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(roi_percent=msg.text.strip())
    await msg.answer("Enter SOL profit (e.g., 6.92):")
    await state.set_state(BonkForm.sol_profit)

@dp.message(BonkForm.sol_profit)
async def bb_sol_profit(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(sol_profit=msg.text.strip())
    await msg.answer("Enter token address:")
    await state.set_state(BonkForm.wallet_address)

@dp.message(BonkForm.wallet_address)
async def bb_wallet(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(wallet_address=msg.text.strip())
    await msg.answer("Enter Entry Market Cap (e.g., 2.6K @ 0.0005):")
    await state.set_state(BonkForm.entry_mc)

@dp.message(BonkForm.entry_mc)
async def bb_entry_mc(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(entry_mc=msg.text.strip())
    await msg.answer("Enter Current Market Cap (e.g., 3.1K @ 0.0011):")
    await state.set_state(BonkForm.current_mc)

@dp.message(BonkForm.current_mc)
async def bb_current_mc(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    await state.update_data(current_mc=msg.text.strip())
    await msg.answer("Enter Duration (format: 00d 00hr 00min):")
    await state.set_state(BonkForm.duration)

@dp.message(BonkForm.duration)
async def bb_duration(msg: types.Message, state: FSMContext):
    if not is_authorized(msg.from_user.id):
        await msg.answer("Access denied.")
        await state.clear()
        return
    data = await state.get_data()
    username = msg.from_user.username or msg.from_user.first_name
    pfp_bytes = await fetch_user_pfp(msg.from_user.id)

    payload = {
        "token_name": data.get("token_name", ""),
        "token_symbol": data.get("token_symbol", ""),
        "roi_percent": data.get("roi_percent", ""),
        "pnl_amount": f"+{data.get('sol_profit', '0')} SOL",
        "wallet_address": data.get("wallet_address", ""),
        "entry_mc": data.get("entry_mc", ""),
        "current_mc": data.get("current_mc", ""),
        "duration": msg.text.strip(),
        "username": username,
        "pfp_bytes": pfp_bytes
    }

    try:
        image_path = generate_bonkbot(payload)
        await msg.answer_photo(FSInputFile(image_path), caption=f"✅ Generated Bonkbot PNL for @{username}")
    except Exception as e:
        logging.error(f"Error generating Bonkbot image: {e}\n{traceback.format_exc()}")
        await msg.answer(f"❌ Failed to generate Bonkbot PNL: {str(e)}. Check logs for details.")

    await msg.answer("Back to main menu:", reply_markup=main_menu())
    await state.set_state(Menu.choose)

# ===== TEST PFP COMMAND =====
@dp.message(Command("test_pfp"))
async def test_pfp(msg: types.Message):
    pfp_bytes = await fetch_user_pfp(msg.from_user.id)
    await msg.answer(f"PFP fetched: {'Success' if pfp_bytes else 'None'}")

# ===== COMMAND MENU =====
async def set_commands():
    commands = [
        BotCommand(command="start", description="Open Main Menu"),
        BotCommand(command="test_pfp", description="Test Profile Photo Fetch"),
    ]
    await bot.set_my_commands(commands)

# ===== RUN BOT =====
async def main():
    await set_commands()
    logging.info("🤖 XE Bot is running...")
    await dp.start_polling(bot)

if __name__ == "__main__":

    asyncio.run(main())
