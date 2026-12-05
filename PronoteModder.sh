#!/usr/bin/env bash
# Pronote Modder - Linux launcher
export PYTHONIOENCODING=utf-8

# Title
echo -ne "\033]0;Pronote Modder\007"

# Green banner
GREEN='\033[92m'
RESET='\033[0m'
clear
echo -e "${GREEN}"
cat scripts/banner.txt
echo -e "${RESET}"
echo
echo "  Choose a theme:"
echo
echo "   1) Gray           6) OLED Black"
echo "   2) Pink           7) Electric Blue"
echo "   3) Blue           8) Red"
echo "   4) Green          9) Orange"
echo "   5) Purple        10) Cyan"
echo
read -rp "[?] Enter a number -> " choice

case "$choice" in
  1) theme=gray ;;
  2) theme=pink ;;
  3) theme=blue ;;
  4) theme=green ;;
  5) theme=purple ;;
  6) theme=oled ;;
  7) theme=electric_blue ;;
  8) theme=red ;;
  9) theme=orange ;;
  10) theme=cyan ;;
  *) echo "Invalid choice."; exit 1 ;;
esac

python3 scripts/build.py "$theme"
echo
read -rp "Press Enter to continue..." _