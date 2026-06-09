import discord
from discord.ext import commands
import json
import os

# ══════════════════════════════════════════
#  إعدادات البوت
# ══════════════════════════════════════════
TOKEN = os.getenv("TOKEN")
ROLES_FILE = "saved_roles.json"       # ملف حفظ الرتب

intents = discord.Intents.default()
intents.members = True                # ضروري عشان يشوف الأعضاء

bot = commands.Bot(command_prefix="!", intents=intents)

# ══════════════════════════════════════════
#  دوال حفظ / قراءة الرتب
# ══════════════════════════════════════════

def load_roles() -> dict:
    """يقرأ ملف الرتب المحفوظة"""
    if os.path.exists(ROLES_FILE):
        with open(ROLES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_roles(data: dict):
    """يحفظ الرتب في ملف JSON"""
    with open(ROLES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ══════════════════════════════════════════
#  أحداث البوت
# ══════════════════════════════════════════

@bot.event
async def on_ready():
    print(f"✅ البوت شغال كـ {bot.user}")

@bot.event
async def on_member_remove(member: discord.Member):
    """لما عضو يخرج → نحفظ رتبه"""
    # نتجاهل الرتبة الافتراضية @everyone
    role_ids = [
        str(role.id)
        for role in member.roles
        if role.name != "@everyone"
    ]

    if not role_ids:
        return  # ما عنده رتب، مافي شي نحفظه

    data = load_roles()
    data[str(member.id)] = role_ids
    save_roles(data)

    print(f"💾 حُفظت رتب {member.name}: {[r.name for r in member.roles if r.name != '@everyone']}")

@bot.event
async def on_member_join(member: discord.Member):
    """لما عضو يرجع → نرجعله رتبه"""
    data = load_roles()
    user_id = str(member.id)

    if user_id not in data:
        print(f"ℹ️  {member.name} عضو جديد أو ما عنده رتب محفوظة.")
        return

    guild = member.guild
    roles_to_add = []

    for role_id in data[user_id]:
        role = guild.get_role(int(role_id))
        if role and role < guild.me.top_role:  # البوت ما يقدر يعطي رتبة أعلى منه
            roles_to_add.append(role)

    if roles_to_add:
        try:
            await member.add_roles(*roles_to_add, reason="استعادة الرتب تلقائياً")
            print(f"✅ رُجعت رتب {member.name}: {[r.name for r in roles_to_add]}")
        except discord.Forbidden:
            print(f"❌ البوت ما عنده صلاحية لإعطاء الرتب لـ {member.name}")
        except Exception as e:
            print(f"❌ خطأ غير متوقع: {e}")
    else:
        print(f"⚠️  كل رتب {member.name} إما اتحذفت أو أعلى من البوت.")

# ══════════════════════════════════════════
#  أوامر إدارية (اختيارية)
# ══════════════════════════════════════════

@bot.command(name="checkrestore")
@commands.has_permissions(administrator=True)
async def check_restore(ctx, member: discord.Member):
    """يعرض الرتب المحفوظة لعضو معين"""
    data = load_roles()
    user_id = str(member.id)

    if user_id not in data:
        await ctx.send(f"❌ ما في رتب محفوظة لـ {member.mention}")
        return

    guild = ctx.guild
    role_names = []
    for rid in data[user_id]:
        role = guild.get_role(int(rid))
        role_names.append(role.name if role else f"[محذوفة: {rid}]")

    await ctx.send(f"📋 الرتب المحفوظة لـ {member.mention}:\n" + "\n".join(f"• {r}" for r in role_names))

@bot.command(name="clearrestore")
@commands.has_permissions(administrator=True)
async def clear_restore(ctx, member: discord.Member):
    """يمسح الرتب المحفوظة لعضو معين"""
    data = load_roles()
    user_id = str(member.id)

    if user_id in data:
        del data[user_id]
        save_roles(data)
        await ctx.send(f"🗑️ تم مسح الرتب المحفوظة لـ {member.mention}")
    else:
        await ctx.send(f"❌ ما في رتب محفوظة لـ {member.mention}")

# ══════════════════════════════════════════
#  تشغيل البوت
# ══════════════════════════════════════════
bot.run(TOKEN)
