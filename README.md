# 🔍 Smart Lost and Found System

## 📌 Project Overview

The **Smart Lost and Found System** is a web-based application developed to help students report, search, and recover lost and found items easily.

The system provides a centralized platform where users can report lost or found belongings, view available items, and submit claims. It also includes an admin panel to manage item claims and verify returned items.

## ✨ Features

- **User Registration:** Students can create an account.
- **User Login:** Secure login using email and password.
- **Report Lost Items:** Users can submit details of lost belongings.
- **Report Found Items:** Users can report items they have found.
- **Item Search:** Search items by name, category, or location.
- **Smart Matching:** Matches lost and found reports based on item name, category, location, and date.
- **Claim Management:** Users can submit claims for found items.
- **Admin Dashboard:** Admin can view reports and approve or reject claims.
- **Image Upload:** Users can upload item photographs.
- **Student Dashboard:** Users can track their reported items and claims.

## 🛠️ Technologies Used

- **Frontend:** HTML, CSS
- **Backend:** Python (Flask)
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy
- **Authentication:** Werkzeug Password Hashing

## 📂 Project Structure

```text
Smart-Lost-and-Found/
│
├── app.py
│
├── instance/
│   └── lost_found.db
│
├── static/
│   ├── uploads/
│   └── style.css
│
├── templates/
│   ├── index.html
│   ├── login
