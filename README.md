# CampusTrade

CampusTrade is a student marketplace web application designed for Qassim University students. The platform provides a secure and convenient environment where students can buy and sell textbooks, electronics, dorm essentials, sports equipment, and other campus-related items.

## Overview

CampusTrade is a Flask-based web application that enables students to create accounts, list products, browse marketplace listings, communicate with other users, and receive notifications about marketplace activities.

The project was developed as an academic team project and demonstrates full-stack web development concepts, including user authentication, database management, messaging systems, and marketplace functionality.

## Features

* User registration and authentication
* Qassim University email validation (`@qu.edu.sa`)
* Student profiles with personal and academic information
* Product listing with category, condition, price, and image URL
* Marketplace browsing by category
* Product search functionality
* Product detail pages
* Booking system for interested buyers
* Direct messaging between users
* Inbox with conversation management
* In-app notification system
* Mark products as sold
* Delete owned listings

## Technologies Used

* Python
* Flask
* Flask-SQLAlchemy
* Flask-Bcrypt
* Flask-Login
* SQLite
* HTML5
* CSS3
* Bootstrap

## Project Structure

```text
CampusTrade/
├── app.py
├── requirements.txt
├── instance/
│   └── site.db
├── static/
│   ├── style.css
│   ├── cart.jpeg
│   ├── logo.jpeg
│   └── images/
│       └── placeholder.jpg
└── templates/
    ├── index.html
    ├── marketplace.html
    ├── product_detail.html
    ├── list_product.html
    ├── profile.html
    ├── edit_profile.html
    ├── login.html
    ├── sign_up.html
    ├── inbox.html
    ├── chat.html
    ├── notifications.html
    └── search_results.html
```

## Getting Started

### Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/campustrade.git
cd campustrade/CampusTrade
```

### Create a Virtual Environment

```bash
python -m venv venv
```

### Activate the Virtual Environment

**Windows**

```bash
venv\Scripts\activate
```

**macOS/Linux**

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the Application

```bash
python app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000
```

## How It Works

1. Students create an account using a valid Qassim University email address.
2. Users can create listings for items they wish to sell.
3. Buyers browse the marketplace or search for products.
4. Interested buyers can book an item and initiate contact with the seller.
5. Sellers receive notifications regarding buyer interest.
6. Buyers and sellers communicate through the built-in messaging system.
7. Sellers can mark listings as sold or remove them from the marketplace.

## Team

Developed by:

* Re'am — GitHub: [@REAM-02](https://github.com/REAM-02)
* Shuruq Althowaibi — GitHub: [@Shuruq-Althowaibi](https://github.com/Shuruq-Althowaibi)

## Future Improvements

* Product image uploads instead of image URLs
* Advanced filtering and sorting options
* Favorite and wishlist functionality
* Real-time chat updates
* Enhanced notification management
* Deployment to a cloud hosting platform

## License

This project was developed for academic and educational purposes.
