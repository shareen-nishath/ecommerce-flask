from flask import Flask, render_template, redirect, url_for, request, flash, session, jsonify, abort 
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from models import db, User, Product, CartItem, WishlistItem, Order, Category 
from flask_migrate import Migrate
import json
import os
import re
from werkzeug.utils import secure_filename
from sqlalchemy import func

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shopzone.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)


login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ========================== ROUTES ==========================

@app.route('/')
def home():
    categories = Category.query.all()
    products = Product.query.limit(8).all()
    top_picks = Product.query.filter_by(is_top_pick=True).limit(8).all()
    offers = Product.query.filter_by(is_offer=True).limit(8).all()
    return render_template('home.html', categories=categories, products=products, top_picks=top_picks, offers=offers)



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            flash("Logged in successfully!", "success")

            # Redirect based on user type
            if user.is_admin:
                return redirect(url_for('admin_panel'))
            else:
                return redirect(url_for('home'))
        else:
            flash("Invalid credentials. Try again.", "danger")
            return redirect(url_for('login'))
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email'].strip().lower()
        password = request.form['password']

        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('Username or email already exists.', 'danger')
            return render_template('signup.html')

        new_user = User(username=username, email=email)
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Signup successful. You can now log in.', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/live-search')
def live_search():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify([])

    results = Product.query.filter(Product.name.ilike(f"%{query}%")).limit(10).all()

    return jsonify([
        {"name": p.name, "price": p.price, "slug": p.slug}
        for p in results
    ])


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("\ud83d\udc4b You’ve been logged out!", "info")
    return redirect(url_for('home'))

@app.route('/wishlist')
@login_required
def wishlist():
    wishlist_items = WishlistItem.query.filter_by(user_id=current_user.id).all()
    products = [item.product for item in wishlist_items]
    return render_template('wishlist.html', products=products)

@app.route('/add-to-wishlist/<int:product_id>', methods=['POST'])
@login_required
def add_to_wishlist(product_id):
    exists = WishlistItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if not exists:
        db.session.add(WishlistItem(user_id=current_user.id, product_id=product_id))
        db.session.commit()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'message': 'Added to wishlist'}), 200
    return redirect(request.referrer or url_for('home'))

@app.route('/remove-from-wishlist/<int:product_id>', methods=['POST'])
@login_required
def remove_from_wishlist(product_id):
    item = WishlistItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'message': 'Removed from wishlist'}), 200
    return redirect(url_for('wishlist'))

@app.route('/cart')
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/cart-count')
@login_required
def cart_count():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total_quantity = sum(item.quantity for item in cart_items)
    return jsonify({'count': total_quantity})

@app.route('/remove-from-cart/<int:item_id>', methods=['POST'])
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Item removed from cart.", "success")
    return redirect(url_for('cart'))

@app.route('/update_cart_quantity/<int:item_id>', methods=['POST'])
@login_required
def update_cart_quantity(item_id):
    action = request.form.get('action')
    item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()

    if action == 'increase':
        item.quantity += 1
    elif action == 'decrease':
        if item.quantity > 1:
            item.quantity -= 1
        else:
            db.session.delete(item)
            db.session.commit()
            flash("Item removed from cart.", "info")
            return redirect(url_for('cart'))

    db.session.commit()
    flash("Cart updated!", "success")
    return redirect(url_for('cart'))

@app.route('/add-to-cart/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()

    if cart_item:
        cart_item.quantity += 1
    else:
        cart_item = CartItem(user_id=current_user.id, product_id=product_id, quantity=1)
        db.session.add(cart_item)

    db.session.commit()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'message': 'Product added to cart'})
    flash('Product added to cart.', 'success')
    return redirect(request.referrer or url_for('home'))





@app.route('/product/<slug>')
def product_detail(slug):
    product = Product.query.filter_by(slug=slug).first_or_404()
    suggested_products = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id
    ).limit(4).all()

    return render_template('product.html', product=product, suggested_products=suggested_products)


@app.route('/my-orders')
@login_required
def my_orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.timestamp.desc()).all()
    
    enriched_orders = []
    for order in orders:
        try:
            items_data = json.loads(order.items)  # [{"product_id": 1, "quantity": 2}, ...]
            products = []
            for item in items_data:
                product = Product.query.get(item['product_id'])
                if product:
                    products.append({
                        'product': product,
                        'quantity': item['quantity']
                    })
            enriched_orders.append({
                'order': order,
                'products': products
            })
        except:
            pass

    return render_template('my_orders.html', orders=enriched_orders)



@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    buy_now_product = session.pop('buy_now', None)
    if buy_now_product:
        products = [{
            'id': buy_now_product['id'],
            'title': buy_now_product['title'],
            'image': buy_now_product['image'],
            'price': buy_now_product['price'],
            'quantity': 1,
            'total_price': buy_now_product['price']
        }]
        total = buy_now_product['price']
    else:
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        products = []
        total = 0
        for item in cart_items:
            product = Product.query.get(item.product_id)
            if product:
                products.append({
                    'id': product.id,
                    'title': product.name,
                    'image': product.image,
                    'price': product.price,
                    'quantity': item.quantity,
                    'total_price': product.price * item.quantity
                })
                total += product.price * item.quantity
    return render_template('checkout.html', products=products, total=total)

@app.route('/place-order', methods=['POST'])
@login_required
def place_order():
    user_id = current_user.id
    shipping_address = request.form.get("shipping_address")

    if not shipping_address:
        flash("Shipping address is required.", "warning")
        return redirect(url_for('checkout'))

    cart_items = CartItem.query.filter_by(user_id=user_id).all()
    if not cart_items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('cart'))

    # Build order item summary
    items = []
    total_price = 0
    for item in cart_items:
        product = Product.query.get(item.product_id)
        item_data = {
            "product_id": product.id,
            "title": product.name,
            "price": product.price,
            "quantity": item.quantity
        }
        items.append(item_data)
        total_price += product.price * item.quantity

    # Save to Order table
    order = Order(
        user_id=user_id,
        items=json.dumps(items),
        total_price=total_price,
        shipping_address=shipping_address
    )
    db.session.add(order)

    # Clear the cart
    for item in cart_items:
        db.session.delete(item)

    db.session.commit()
    flash("🎉 Order placed successfully!", "success")
    return redirect(url_for('my_orders'))


@app.route('/buy-now/<product_id>', methods=['POST'])
@login_required
def buy_now(product_id):
    product = Product.query.get_or_404(product_id)
    session['buy_now'] = {
        'id': product.id,
        'title': product.name,
        'image': product.image,
        'price': product.price
    }
    return '', 204

@app.route('/order-summary')
@login_required
def order_summary():
    return render_template('order-summary.html')


# Admin Dashboard
@app.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        abort(403)
    products = Product.query.all()
    categories = Category.query.all()
    return render_template('admin_dashboard.html', products=products, categories=categories)

@app.route('/category/<slug>')
def view_category(slug):
    category = Category.query.filter_by(slug=slug).first_or_404()
    products = Product.query.filter_by(category_id=category.id).all()
    return render_template('category.html', category=category, products=products)

@app.route('/all-categories')
def all_categories():
    categories = Category.query.all()
    return render_template('all_categories.html', categories=categories)

@app.route('/all-offers')
def all_offers():
    offers = Product.query.filter_by(is_offer=True).all()
    return render_template('all_offers.html', offers=offers)

@app.route('/top-picks')
def top_picks():
    products = Product.query.filter_by(is_top_pick=True).all()
    return render_template('all_top_picks.html', products=products)

@app.route('/admin/toggle-top-pick/<int:product_id>', methods=['POST'])
@login_required
def toggle_top_pick(product_id):
    if not current_user.is_admin:
        abort(403)
    product = Product.query.get_or_404(product_id)
    product.is_top_pick = not product.is_top_pick
    db.session.commit()
    return redirect(url_for('admin_panel'))


@app.route('/admin/toggle-offer/<int:product_id>', methods=['POST'])
@login_required
def toggle_offer(product_id):
    if not current_user.is_admin:
        abort(403)
    product = Product.query.get_or_404(product_id)
    product.is_offer = not product.is_offer
    db.session.commit()
    return redirect(url_for('admin_panel'))


def slugify(text):
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '-', text)


@app.route('/admin/add_category', methods=['GET', 'POST'])
@login_required
def add_category():
    if request.method == 'POST':
        name = request.form['name']
        slug = slugify(name)

        image_file = request.files['image']
        image_filename = None

        if image_file and image_file.filename != '':
            ext = os.path.splitext(image_file.filename)[1]
            image_filename = slug + ext
            image_path = os.path.join('static/images', image_filename)
            image_file.save(image_path)

        new_category = Category(name=name, slug=slug, image=image_filename)
        db.session.add(new_category)
        db.session.commit()
        flash('Category added successfully!', 'success')
        return redirect(url_for('admin_panel'))


    return render_template('add_category.html')



@app.route('/admin/add-product', methods=['GET', 'POST'])
@login_required
def admin_add_product():
    if not current_user.is_admin:
        abort(403)

    categories = Category.query.all()  # ✅ Fetch all categories

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        category_id = int(request.form['category_id'])
        overview = request.form['overview']
        specifications = request.form['specifications']
        # Convert to HTML bullet list
        formatted_specs = ''.join(f"<li>{line.strip()}</li>" for line in specifications.splitlines() if line.strip())
        specifications = f"<ul>{formatted_specs}</ul>"

        image_file = request.files['image']
        image_filename = None

        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            image_path = os.path.join('static/images', filename)
            image_file.save(image_path)
            image_filename = f'images/{filename}'  # 👈 correct image path stored in DB

        slug = slugify(name)
        existing_count = Product.query.filter(Product.slug.like(f"{slug}%")).count()
        if existing_count:
            slug = f"{slug}-{existing_count + 1}"

        new_product = Product(
            name=name,
            slug=slug,
            description=description,
            price=price,
            image=image_filename,
            category_id=category_id,
            overview=overview,
            specifications=specifications
        )
        db.session.add(new_product)
        db.session.commit()

        flash('Product added successfully!', 'success')  # ✅ Success message

        return redirect(url_for('admin_panel'))

    return render_template('admin_add_product.html', categories=categories)  # ✅ Pass categories



# Delete Product
@app.route('/admin/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        abort(403)
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    return redirect(url_for('admin_panel'))

# Edit Product (load form)
@app.route('/admin/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    if not current_user.is_admin:
        abort(403)

    product = Product.query.get_or_404(product_id)

    if request.method == 'POST':
        product.name = request.form['name']
        product.price = float(request.form['price'])

        # ✅ Fetch Category by ID
        category_id = int(request.form['category'])
        product.category = Category.query.get(category_id)

        product.overview = request.form['overview']

        # ✅ Convert plain text specs to HTML bullet list
        raw_specifications = request.form['specifications']
        formatted_specs = ''.join(f"<li>{line.strip()}</li>" for line in raw_specifications.splitlines() if line.strip())
        product.specifications = f"<ul>{formatted_specs}</ul>"

        db.session.commit()
        return redirect(url_for('admin_panel'))

    categories = Category.query.all()

    # ✅ Convert HTML <li> back to plain text lines for editing
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(product.specifications or "", "html.parser")
    plain_specs = '\n'.join(li.get_text() for li in soup.find_all('li'))

    return render_template('admin_edit_product.html', product=product, categories=categories, plain_specs=plain_specs)





# View Orders
@app.route('/admin/orders')
def admin_orders():
    # Code to display all orders
    return render_template('admin_orders.html')


# View Users (optional)
@app.route('/admin/users')
def admin_users():
    # Code to display all registered users
    return render_template('admin_users.html')


# ========================== Run App ==========================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
