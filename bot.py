#!/usr/bin/env python3

import sys
import asyncio
import random
import json
from typing import Final

import discord
from discord.ext import commands
from discord import app_commands


# self.greet_channels is keyed with ints.
# json keys can only be strings.
# while saving dict to json Python will convert ints to strs
# but when loading those str keys when you want ints... you need this
def json_keys_str_to_int(obj: dict) -> dict:
    try:
        return {int(key):val for key, val in obj.items()}
    except ValueError:
        return obj

class AskBot(commands.Bot):
    CURRENT_PATH: Final[str] = sys.path[0]

    def __init__(self) -> None:
        self.token_str: str = ""
        self.wordlist: list[str] = []
        self.greet_channels: dict[int, int] = {}
        self.read_files()

        if len(self.wordlist) < 3:
            print("Please provide at least 3 words in 'wordlist' file (each in new line).", file=sys.stderr)
            sys.exit(1)

        intents = discord.Intents(guilds=True, members=True)
        super().__init__(command_prefix="ask.", intents=intents)

        return

    async def setup_hook(self) -> None:
        await self.add_cog(AskCommands(self))
        await self.add_cog(AskEvents(self))

        await self.tree.sync()

    def run(self) -> None:
        super().run(self.token_str, reconnect=True)

    async def on_ready(self) -> None:
        if self.user is not None: # it will not be None but shut up Python.
            print(f"#BOOT# running as {self.user.name}, discord.py version {discord.__version__}")

        self.check_greet_channels()

    def read_files(self) -> None:
        try:
            with open(self.CURRENT_PATH + "/token", "r", encoding="UTF-8") as file:
                self.token_str: str = file.read()
        except FileNotFoundError: # maybe there's token.txt
            try:
                with open(self.CURRENT_PATH + "/token.txt", "r", encoding="UTF-8") as filetxt:
                    self.token_str: str = filetxt.read()
            except FileNotFoundError: # okay there's neither
                print("Please provide bot token string inside 'token' or 'token.txt' file.", file=sys.stderr)
                sys.exit(1)

        try:
            with open(self.CURRENT_PATH + "/wordlist", "r", encoding="UTF-8") as file:
                for line in file:
                    self.wordlist.append(line.rstrip())
        except FileNotFoundError: # maybe there's wordlist.txt
            try:
                with open(self.CURRENT_PATH + "/wordlist.txt", "r", encoding="UTF-8") as filetxt:
                    for line in filetxt:
                        self.wordlist.append(line.rstrip())
            except FileNotFoundError: # okay there's neither
                print("Please provide a 'wordlist' or 'wordlist.txt' file with a list of words for the bot to draw from.", file=sys.stderr)
                sys.exit(1)

        try:
            with open(self.CURRENT_PATH + "/greet_channels.json", "r", encoding="UTF-8") as file:
                self.greet_channels = json.load(file, object_hook=json_keys_str_to_int)
        except FileNotFoundError:
            print("'greet_channels.json' not found. No greet channels set.")
        except json.JSONDecodeError:
            print("Could not correctly load data from 'greet_channels.json'. Greet channels for guilds not set.", file=sys.stderr)

    def save_files(self) -> None:
        with open(self.CURRENT_PATH + "/greet_channels.json", "w", encoding="UTF-8") as file:
            json.dump(self.greet_channels, file)

    def check_greet_channels(self) -> None:
        """Iterate over the guilds that the bot is in and check if greet channel is set, set wrong or not set at all. Inform user accordingly."""

        for guild in self.guilds:
            if guild.id in self.greet_channels:

                greet_channel = guild.get_channel(self.greet_channels[guild.id])
                if greet_channel is not None:
                    print(f"Guild \"{guild.name}\" (id: {guild.id}) - greet channel set as #{greet_channel.name} (id: {greet_channel.id})")
                else:
                    print(f"Guild \"{guild.name}\" (id: {guild.id}) - greet channel was set as id: {self.greet_channels[guild.id]}, but channel no longer exists!")

            else:
                print(f"Guild \"{guild.name}\" (id: {guild.id}) - greet channel NOT SET - please remember to set using '/greet_channel' command")


class AskCommands(commands.Cog):
    def __init__(self, bot: AskBot):
        self.bot = bot

    @app_commands.command(name="greet_channel", description="Set greet channel")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(channel="The greet channel to send questions in")
    async def set_greet_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Set the channel where the bot will send questions to new guild members."""

        self.bot.greet_channels[channel.guild.id] = channel.id

        self.bot.save_files()

        await interaction.response.send_message(content=f"Greet channel has been set as {channel.mention}.", ephemeral=True)
        return

class AskEvents(commands.Cog):
    def __init__(self, bot: AskBot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if member.guild.id not in self.bot.greet_channels:
            print(f"Greet channel not set for guild {member.guild.name} (id: {member.guild.id})!")
            return

        greet_channel_id: int = self.bot.greet_channels[member.guild.id]
        channel = member.guild.get_channel(greet_channel_id)
        picked_words = random.sample(self.bot.wordlist, 3)
        if isinstance(channel, discord.TextChannel): # it will always BE instance but shut up Python.
            await asyncio.sleep(2)
            await channel.send(content=f"{member.mention} {picked_words[0]}, {picked_words[1]} or {picked_words[2]}?")

        return

if __name__ == "__main__":
    bot = AskBot()
    bot.run()
