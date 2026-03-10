# Notion Reservation & Cleaning Automation

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Node.js](https://img.shields.io/badge/Node.js-14+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

A robust automation system that synchronizes Notion reservation data with KakaoTalk notifications via Solapi. This project automates cleaning staff assignments and sends real-time/scheduled reminders to both staff and customers.

## 🚀 Key Features

-   **Automated Cleaning Assignment**: Automatically assigns "Front" and "Back" cleaning staff in Notion based on a predefined weekly schedule.
-   **KakaoTalk Notifications**: Integrates with Solapi to send Alimtalk (KakaoTalk Templates).
-   **Dual Notification System**: Sends immediate confirmations and schedules reminders 2 hours before the event.
-   **Notion Integration**: Real-time synchronization with Notion databases.
-   **Flexible Management**: Includes utilities to list and cancel scheduled messages.

## 🛠️ Tech Stack

-   **Language**: Python 3.8+, JavaScript (Node.js)
-   **Core Libraries**: `notion-client`, `solapi`, `python-dotenv`, `axios`
-   **Infrastructure**: Notion API, Solapi API

## 📋 Prerequisites

-   Python 3.8 or higher
-   Node.js 14 or higher
-   Notion Integration Token & Database ID
-   Solapi API Key & Secret

## ⚙️ Installation & Setup

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/woojin0220/Reservation-Automation.git
    cd Reservation-Automation
    ```

2.  **Install dependencies**:
    ```bash
    # Python dependencies
    pip install -r requirements.txt

    # Node.js dependencies
    npm install
    ```

3.  **Environment Variables**:
    Copy the `.env.example` file to create your own `.env` file and fill in your credentials.
    ```bash
    cp .env.example .env
    ```

## 📂 Project Structure

-   `reserving_automation.py`: Main script for Notion query and KakaoTalk sending.
-   `assign_cleaning.py`: Automated logic for assigning cleaning duties.
-   `cleaning_notice.py`: Specialized script for cleaning-specific notifications.
-   `reserved_message.js`: Utility for viewing scheduled Solapi messages.
-   `delete_reserved_message.js`: Utility for deleting scheduled Solapi messages.

## 🚦 Usage

### Cleaning Assignment
To automatically assign cleaners based on the schedule:
```bash
python assign_cleaning.py
```

### Notification Automation
To process new reservations and send notifications:
```bash
python reserving_automation.py
```

### Managing Scheduled Messages
```bash
# List all pending messages
node reserved_message.js

# Delete all pending messages
node delete_reserved_message.js
```

## 🛡️ Security

This project uses environment variables (`.dotenv`) to manage sensitive API keys. Never commit your `.env` file to version control. Refer to `.env.example` for required fields.

---
*Created by [woojin0220](https://github.com/woojin0220)*
