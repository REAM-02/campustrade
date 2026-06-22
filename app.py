from flask import Flask, render_template, url_for, request, redirect, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, current_user, logout_user, login_required
from datetime import datetime
from sqlalchemy import or_, desc, func

# --- 1. Flask App Setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_strong_and_unique_secret_key_123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# --- 2. Login Manager ---
@login_manager.user_loader
def load_user(user_id):
    """Fetch user from database using their ID"""
    return User.query.get(int(user_id))

# --- 3. Database Models (الجداول) ---

class User(db.Model, UserMixin):
    """User Table"""
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False) # Hashed Password
    location = db.Column(db.String(100), nullable=False, default='Buraidah') # Location field added
    major = db.Column(db.String(100), nullable=False, default='General')
    
    products = db.relationship('Product', backref='seller', lazy=True)
    notifications = db.relationship('Notification', backref='recipient', lazy=True)
    
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy='dynamic')
    received_messages = db.relationship('Message', foreign_keys='Message.recipient_id', backref='recipient', lazy='dynamic')

    def __repr__(self):
        return f"User('{self.full_name}', '{self.email}', Location: '{self.location}', Major: '{self.major}')"

class Product(db.Model):
    """Product Listing Table"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    condition = db.Column(db.String(50), nullable=False)
    image_url = db.Column(db.String(200), default='images/placeholder.jpg')
    status = db.Column(db.String(20), nullable=False, default='Active') # Active, Sold, or Reserved
    
    # === إصلاح IntegrityError: تمت إضافة حقل تاريخ الإدراج بقيمة افتراضية ===
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    # ====================================================================
    
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f"Product('{self.name}', '{self.price}', Status: {self.status})"

class Notification(db.Model):
    """In-App Notification Table"""
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f"Notification('{self.content[:30]}...', Read: {self.is_read})"

class Message(db.Model):
    """Direct Message Table"""
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f"Message(From: {self.sender_id}, To: {self.recipient_id})"

# Create database tables if they don't exist
with app.app_context():
    # يجب حذف ملف site.db وإعادة تشغيل التطبيق بعد هذا التغيير
    db.create_all()


# --- 4. Global Variables and Request Preprocessing ---

@app.before_request
def before_request():
    """Processes before each request to setup global variables like unread notifications count"""
    if current_user.is_authenticated:
        # Calculate unread notifications count
        current_user.unread_notifications_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        # Calculate unread messages count (for the messaging icon badge)
        current_user.unread_messages_count = Message.query.filter_by(recipient_id=current_user.id, is_read=False).count()
    else:
        # Avoid error when current_user is AnonymousUserMixin
        current_user.unread_notifications_count = 0
        current_user.unread_messages_count = 0


# --- 5. Application Routes (المسارات) ---

@app.route('/')
@app.route('/index')
def home():
    """Renders the home page"""
    return render_template('index.html', title='Home')

@app.route('/marketplace')
def marketplace():
    """
    Renders the Marketplace page and handles product filtering by category.
    """
    category_filter = request.args.get('category')
    
    # Query only Active products
    query = Product.query.filter_by(status='Active')
    
    if category_filter:
        query = query.filter_by(category=category_filter)
    
    # === تحسين الفرز: الفرز حسب تاريخ الإضافة (الأحدث أولاً) ===
    products = query.order_by(Product.date_posted.desc()).all()
    # =======================================================
    
    return render_template('marketplace.html', 
                           title='Marketplace', 
                           products=products,
                           current_category=category_filter)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    """Renders the detail page for a specific product"""
    product = Product.query.get_or_404(product_id)
    
    # === تحسين: منع عرض المنتجات غير النشطة لغير المالك ===
    if product.status != 'Active':
        if not current_user.is_authenticated or product.seller_id != current_user.id:
            flash('This item is no longer available.', 'warning')
            return redirect(url_for('marketplace'))
    # =================================================
    
    return render_template('product_detail.html', title=product.name, product=product)

@app.route('/product/<int:product_id>/book', methods=['POST'])
@login_required
def book_product(product_id):
    """
    Handles product booking (initiate contact) and creates a notification for the seller.
    Also starts a conversation with the seller if one doesn't exist.
    """
    product = Product.query.get_or_404(product_id)
    seller = product.seller

    if product.status != 'Active':
        flash('This item is already sold or unavailable.', 'danger')
        return redirect(url_for('product_detail', product_id=product.id))
    
    if product.seller_id == current_user.id:
        flash('You cannot book your own listing.', 'danger')
        return redirect(url_for('product_detail', product_id=product.id))

    # 1. Create the notification for the seller
    notification_content = (
        f"Item '{product.name}' has been booked by {current_user.full_name} ({current_user.location}). "
        f"They will contact you via chat to finalize the sale."
    )
    
    new_notification = Notification(
        content=notification_content,
        user_id=seller.id
    )
    db.session.add(new_notification)
    
    # 2. Add an introductory message to start the conversation
    intro_message = Message(
        sender_id=current_user.id,
        recipient_id=seller.id,
        content=f"Hello, I'm interested in buying your item: {product.name} (ID: {product.id})."
    )
    db.session.add(intro_message)
    
    db.session.commit()
    
    # === مسار Redirect تمت مراجعته للتأكد من نجاحه ===
    flash(f'Success! You have initiated contact to book the item "{product.name}". The seller ({seller.full_name}) has been notified. Send your first message!', 'success')
    return redirect(url_for('chat', other_user_id=seller.id)) # Redirect to start chat with seller
    # ===============================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handles user registration"""
    if current_user.is_authenticated:
        return redirect(url_for('home'))

    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password')
        location = request.form.get('location')
        major = request.form.get('major')

        # --- NEW: Enforcing @qu.edu.sa Email Domain ---
        if not email.endswith('@qu.edu.sa'):
            flash('Registration requires a valid Qassim University email ending with @qu.edu.sa', 'danger')
            return redirect(url_for('register'))
        
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('This email is already registered. Please login instead.', 'danger')
            return redirect(url_for('register'))

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(full_name=full_name, email=email, password=hashed_password, location=location, major=major)
        db.session.add(user)
        db.session.commit()
        
        flash(f'Account created successfully for {full_name} ({major} in {location})! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('sign_up.html', title='Register')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles user login"""
    if current_user.is_authenticated:
        return redirect(url_for('home'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user, remember=True)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('profile', user_id=user.id))
        else:
            flash('Login Failed. Check Email and Password.', 'danger')
            return redirect(url_for('login'))
    
    return render_template('login.html', title='Login')

@app.route('/profile/<int:user_id>')
@login_required 
def profile(user_id):
    """Renders user profile, fetching dynamic data and stats"""
    user_data = User.query.get_or_404(user_id)
    
    # Fetch all user listings (Active and Sold)
    listings = Product.query.filter_by(seller_id=user_id).order_by(Product.status.asc(), Product.date_posted.desc()).all()
    
    # Calculate counts
    active_count = Product.query.filter_by(seller_id=user_data.id, status='Active').count()
    sold_count = Product.query.filter_by(seller_id=user_data.id, status='Sold').count()
    
    # === تحسين: حساب الرسائل غير المقروءة لعرضها في البروفايل ===
    if user_data.id == current_user.id:
        unread_messages_count = Message.query.filter_by(recipient_id=current_user.id, is_read=False).count()
    else:
        unread_messages_count = 0
    # =======================================================
    
    return render_template('profile.html', 
                           title=f"{user_data.full_name}'s Profile", 
                           user=user_data,
                           listings=listings,
                           active_count=active_count, 
                           sold_count=sold_count,
                           # تمرير العدد الإحصائي
                           unread_messages_count=unread_messages_count)

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required 
def edit_profile():
    """Handles profile editing form submission"""
    user = current_user
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        location = request.form.get('location')
        major = request.form.get('major')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if full_name and full_name != user.full_name:
            user.full_name = full_name
        
        if location:
            user.location = location
        
        if major:
            user.major = major
        
        if new_password:
            if new_password != confirm_password:
                flash('New password and confirmation password do not match.', 'danger')
                return redirect(url_for('edit_profile'))
            
            user.password = bcrypt.generate_password_hash(new_password).decode('utf-8')
            flash('Your password has been updated!', 'success')
        
        db.session.commit()
        
        flash('Your profile has been updated successfully!', 'success')
        return redirect(url_for('profile', user_id=user.id))

    return render_template('edit_profile.html', title='Edit Profile', user=user)

@app.route('/search')
def search():
    query = request.args.get('query', '')

    results = Product.query.filter(
        (Product.status == 'Active') & # البحث فقط في المنتجات النشطة
        ((Product.name.ilike(f'%{query}%')) |
         (Product.description.ilike(f'%{query}%')))
    ).order_by(Product.date_posted.desc()).all() # الفرز حسب الأحدث

    return render_template('marketplace.html', products=results, query=query, title=f"Search Results for: {query}")


@app.route('/list_product', methods=['GET', 'POST'])
@login_required
def list_product():
    """Handles product listing form submission"""

    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price_str = request.form.get('price')
        category = request.form.get('category')
        condition = request.form.get('condition')
        image_url = request.form.get('image_url')

        try:
            price = float(price_str)
        except ValueError:
            flash('Invalid price format.', 'danger')
            return redirect(url_for('list_product'))

        # لا حاجة لتعيين date_posted هنا، القيمة الافتراضية في النموذج تتكفل بذلك
        new_product = Product(
            name=name,
            description=description,
            price=price,
            category=category,
            condition=condition,
            image_url=image_url,
            seller_id=current_user.id
        )

        db.session.add(new_product)
        db.session.commit()

        flash(f'Item "{name}" listed successfully!', 'success')
        return redirect(url_for('profile', user_id=current_user.id))

    return render_template('list_product.html', title='List Item for Sale')

@app.route('/product/<int:product_id>/sold', methods=['POST'])
@login_required
def mark_sold(product_id):
    """Marks a product as sold"""
    product = Product.query.get_or_404(product_id)

    if product.seller_id != current_user.id:
        flash('Authorization failed. You are not the owner of this listing.', 'danger')
        return redirect(url_for('profile', user_id=current_user.id))
    
    product.status = 'Sold'
    db.session.commit()
    flash(f'Listing "{product.name}" marked as SOLD!', 'success')
    return redirect(url_for('profile', user_id=current_user.id))


@app.route('/product/<int:product_id>/delete', methods=['POST'])
@login_required
def delete_product(product_id):
    """Deletes a product listing"""
    product = Product.query.get_or_404(product_id)

    if product.seller_id != current_user.id:
        flash('Authorization failed. You are not the owner of this listing.', 'danger')
        return redirect(url_for('profile', user_id=current_user.id))
    
    db.session.delete(product)
    db.session.commit()
    flash(f'Listing "{product.name}" has been permanently deleted.', 'warning')
    return redirect(url_for('profile', user_id=current_user.id))


@app.route('/logout')
@login_required
def logout():
    """Logs out the current user"""
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))

@app.route('/notifications')
@login_required
def notifications():
    """Renders notifications and marks them as read"""
    # Fetch all notifications for the current user, ordered by newest first
    user_notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.timestamp.desc()).all()
    
    # Mark all unread notifications as read when the page is viewed
    for notification in user_notifications:
        if not notification.is_read:
            notification.is_read = True
    db.session.commit()
    
    return render_template('notifications.html', title='Notifications', notifications=user_notifications)

@app.route('/inbox')
@login_required
def inbox():
    """
    Renders the inbox page, showing a summary of active conversations.
    """
    
    # الاستعلام عن جميع الرسائل التي أرسلها أو استقبلها المستخدم
    # ثم جلب IDs المستخدمين الآخرين المشاركين في هذه الرسائل
    involved_users_ids = db.session.query(
        Message.sender_id
    ).filter(
        Message.recipient_id == current_user.id
    ).union(
        db.session.query(Message.recipient_id).filter(Message.sender_id == current_user.id)
    ).distinct().all()

    # تصفية ID المستخدم الحالي من القائمة
    other_user_ids = [uid[0] for uid in involved_users_ids if uid[0] != current_user.id]

    conversations = []
    
    for other_user_id in other_user_ids:
        other_user = User.query.get(other_user_id)
        
        # البحث عن أحدث رسالة في هذه المحادثة الثنائية
        latest_message = Message.query.filter(
            or_(
                (Message.sender_id == current_user.id) & (Message.recipient_id == other_user_id),
                (Message.sender_id == other_user_id) & (Message.recipient_id == current_user.id)
            )
        ).order_by(Message.timestamp.desc()).first()

        if latest_message:
            # حساب الرسائل غير المقروءة في هذه المحادثة (التي أرسلها الطرف الآخر)
            unread_count = Message.query.filter_by(
                sender_id=other_user_id, 
                recipient_id=current_user.id, 
                is_read=False
            ).count()

            conversations.append({
                'user_b': other_user, # الطرف الآخر
                'last_message': latest_message,
                'unread_count': unread_count
            })

    # فرز المحادثات حسب تاريخ أحدث رسالة (الأحدث أولاً)
    conversations.sort(key=lambda x: x['last_message'].timestamp, reverse=True)

    return render_template('inbox.html', title='Inbox', conversations=conversations)

@app.route('/chat/<int:other_user_id>', methods=['GET', 'POST'])
@login_required
def chat(other_user_id):
    """تتعامل مع نافذة الدردشة الفعلية وإرسال الرسائل"""
    other_user = User.query.get_or_404(other_user_id)

    if other_user.id == current_user.id:
        flash("لا يمكنك بدء محادثة مع نفسك.", 'danger')
        return redirect(url_for('inbox'))

    # 1. التعامل مع الرسائل الصادرة (الإرسال)
    if request.method == 'POST':
        content = request.form.get('message_content')
        if content:
            # إنشاء كائن الرسالة
            message = Message(
                sender_id=current_user.id,
                recipient_id=other_user_id,
                content=content
            )
            db.session.add(message)

            # === الإضافة الجديدة: إنشاء إشعار للمستلم ===
            # يتم إنشاء إشعار للمستخدم other_user
            notification_content = f"New message from {current_user.full_name}: \"{content[:30]}...\""
            
            new_notification = Notification(
                content=notification_content,
                user_id=other_user_id  # المستلم هو other_user
            )
            db.session.add(new_notification)
            # ==========================================
            
            db.session.commit()
            
            # إعادة التوجيه إلى GET لمسح النموذج وتحديث الرسائل
            return redirect(url_for('chat', other_user_id=other_user_id))
        else:
            flash("محتوى الرسالة لا يمكن أن يكون فارغًا.", 'danger')
    
    # 2. جلب رسائل المحادثة (GET)
    messages = Message.query.filter(
        or_(
            (Message.sender_id == current_user.id) & (Message.recipient_id == other_user_id),
            (Message.sender_id == other_user_id) & (Message.recipient_id == current_user.id)
        )
    ).order_by(Message.timestamp.asc()).all()

    # 3. وضع علامة "مُقروءة" على الرسائل الواردة غير المقروءة
    incoming_messages = Message.query.filter_by(sender_id=other_user_id, recipient_id=current_user.id, is_read=False).all()
    for message in incoming_messages:
        message.is_read = True
    db.session.commit()
    
    return render_template('chat.html', title=f"Chat with {other_user.full_name}", messages=messages, other_user=other_user)

if __name__ == '__main__':
    # Initial setup to run the app
    app.run(debug=True)