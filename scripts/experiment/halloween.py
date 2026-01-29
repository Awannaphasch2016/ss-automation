#!/usr/bin/env python3
"""
🎃 Halloween Spooky Script 🎃
A fun interactive script with ASCII art, scary messages, and color output.
"""

import time
import random
import sys

# ANSI Color codes
ORANGE = "\033[38;5;208m"
GREEN = "\033[38;5;46m"
PURPLE = "\033[38;5;135m"
RED = "\033[38;5;196m"
RESET = "\033[0m"
BOLD = "\033[1m"

# ASCII Art
GHOST = f"""{PURPLE}
    .---.
   /o o /\\
  (_   _) >
    /|_|\\
    //| |\\\\
   // | | \\\\
  //  | |  \\\\
{RESET}"""

PUMPKIN = f"""{ORANGE}
    ___
   /   \\
  | o o |
  |  >  |
   \\ _ /
    | |
{RESET}"""

BAT = f"""{PURPLE}
   /\_/\\
  ( o.o )
   > ^ <
  /|   |\\
 (_|   |_)
{RESET}"""

SKULL = f"""{RED}
    .---.
   /     \\
  | () () |
  |   >  |
  |  \\_/  |
   \\ --- /
    '---'
{RESET}"""

# Scary messages
SCARY_MESSAGES = [
    "👻 BOO! Did I scare you?",
    "🎃 The pumpkins are watching...",
    "💀 Something wicked this way comes...",
    "🦇 The bats are flying tonight...",
    "🕷️ A spider spins its web in the darkness...",
    "🌙 The moon is watching... always watching...",
    "😱 Beware the creatures of the night!",
    "🔮 The spirits are restless...",
]


def typing_effect(text, delay=0.05):
    """Print text with typing effect."""
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()


def show_ghost():
    """Display ghost ASCII art."""
    print(f"\n{BOLD}{GREEN}👻 A GHOST APPEARS! 👻{RESET}")
    print(GHOST)
    typing_effect(f"{GREEN}*whoooooooosh*{RESET}")


def show_pumpkin():
    """Display pumpkin ASCII art."""
    print(f"\n{BOLD}{ORANGE}🎃 CARVED PUMPKIN 🎃{RESET}")
    print(PUMPKIN)
    typing_effect(f"{ORANGE}*flickers ominously*{RESET}")


def show_random_scare():
    """Show a random ASCII art and scary message."""
    arts = [GHOST, PUMPKIN, BAT, SKULL]
    messages = ["ghost", "pumpkin", "bat", "skull"]

    choice = random.randint(0, 3)
    print(f"\n{BOLD}{RED}⚠️  SOMETHING APPEARS IN THE DARKNESS! ⚠️{RESET}")
    print(arts[choice])

    scary_message = random.choice(SCARY_MESSAGES)
    typing_effect(f"{RED}{scary_message}{RESET}", delay=0.03)


def show_bat():
    """Display bat ASCII art."""
    print(f"\n{BOLD}{PURPLE}🦇 A BAT FLIES BY! 🦇{RESET}")
    print(BAT)
    typing_effect(f"{PURPLE}*flutter flutter*{RESET}")


def show_skull():
    """Display skull ASCII art."""
    print(f"\n{BOLD}{RED}💀 BEHOLD THE SKULL! 💀{RESET}")
    print(SKULL)
    typing_effect(f"{RED}*echoes of the departed*{RESET}")


def display_menu():
    """Display the interactive menu."""
    print(f"\n{BOLD}{ORANGE}{'='*50}{RESET}")
    print(f"{BOLD}{ORANGE}🎃 HALLOWEEN SPOOKY SCRIPT 🎃{RESET}")
    print(f"{BOLD}{ORANGE}{'='*50}{RESET}")
    print(f"{GREEN}1. Show Ghost{RESET}")
    print(f"{ORANGE}2. Show Pumpkin{RESET}")
    print(f"{PURPLE}3. Show Bat{RESET}")
    print(f"{RED}4. Show Skull{RESET}")
    print(f"{PURPLE}5. Random Scare!{RESET}")
    print(f"{BOLD}{RED}6. Exit{RESET}")
    print(f"{BOLD}{ORANGE}{'='*50}{RESET}\n")


def main():
    """Main game loop."""
    print(f"{BOLD}{ORANGE}Welcome to Halloween! 🎃{RESET}")
    typing_effect(f"{GREEN}Choose your spooky adventure...{RESET}", delay=0.02)

    while True:
        display_menu()
        choice = input(f"{BOLD}{ORANGE}Enter your choice (1-6): {RESET}").strip()

        if choice == "1":
            show_ghost()
        elif choice == "2":
            show_pumpkin()
        elif choice == "3":
            show_bat()
        elif choice == "4":
            show_skull()
        elif choice == "5":
            show_random_scare()
        elif choice == "6":
            print(f"\n{BOLD}{ORANGE}🎃 Happy Halloween! See you next year! 🎃{RESET}\n")
            break
        else:
            print(f"{RED}Invalid choice! Please enter a number between 1-6.{RESET}")

        input(f"{BOLD}{GREEN}Press Enter to continue...{RESET}")


if __name__ == "__main__":
    main()
