from flask import Flask, render_template, redirect, request, flash, session
from models import db, Product, Cart, Order, User, Admin

app = Flask(__name__)

app.secret_key = 'qwertyyuiopasdfghjkl'


app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:12345@localhost/aJdatabase'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)


@app.route('/', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        user = User(name=request.form['name'],
        email = request.form['email'],
        password = request.form['password'])


        db.session.add(user)
        db.session.commit()
        return redirect('/login')
    return render_template('register.html')




@app.route('/login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email, password=password).first()

        if user:
            session['id'] = user.id 
            session['username'] = user.name
            return redirect('/product')
        else:
            flash("New in site!! Register Please")
            return redirect('/') 

    return render_template('login.html')





@app.route('/create_admin')
def create_admin():
    admin = Admin(username='admin', password='admin123')
    db.session.add(admin)
    db.session.commit()
    return "Admin created"

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        admin = Admin.query.filter_by(username=username, password=password).first()

        if admin:
            session['admin_logged_in'] = True
            return redirect('/admin/dashboard')
        else:
            flash("Invalid admin credentials")
            return render_template('admin_login.html')

    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect('/admin/login')
    
    orders = Order.query.all()
    return render_template('dashboard.html', orders=orders)

@app.route('/admin/update_order/<int:order_id>', methods=['POST'])
def update_order(order_id):
    if not session.get('admin_logged_in'):
        return redirect('/admin/login')
    
    new_status = request.form['status']
    order = Order.query.get(order_id)
    
    if order:
        order.status = new_status
        db.session.commit()
    
    return redirect('/admin/dashboard')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect('/admin/login')




@app.route('/product')
def home():
    products = Product.query.all()
    print(products)
    return render_template('home.html', products=products)
    return render_template('cart.html', cart_items=cart_items)
    return render_template('order.html', orders_items=orders_items)


@app.route('/check_my_order')
def check_my_order():
    if 'username' not in session:
        flash("Please login to view your orders")
        return redirect('/login')
    return redirect(f'/my_order/{session["username"]}')



@app.route('/add/<int:product_id>')
def add_to_cart(product_id):
    if 'username' not in session:
        flash("Please log in to add items to cart.", "warning")
        return redirect('/login')  

    product = Product.query.get(product_id)
    if product:
        cart_item = Cart(
            product_id=product.id,
            name=product.name,
            price=product.price,
            description=product.description
        )
        db.session.add(cart_item)
        db.session.commit()
        flash(f"{product.name} added to cart!", "success")

    return redirect('/cart')  



@app.route('/cart')
def show_cart():
    cart_items = Cart.query.all()
    return render_template('cart.html', cart_items=cart_items)



@app.route('/remove/<int:cart_id>',methods=['POST'])
def remove_from_cart(cart_id):
    item = Cart.query.get(cart_id)
    if item:
        db.session.delete(item)
        db.session.commit()
    return redirect('/cart')



@app.route('/buy_now/<int:product_id>')
def buy_now(product_id):
    if 'username' not in session:
        flash("Please log in to buy products.")
        return redirect('/login')

    product = Product.query.get(product_id)

    if product:
        # ✅ Save product info to session
        session['product_name'] = product.name
        session['product_price'] = product.price
        session['product_description'] = product.description

        return redirect('/order')  
    else:
        flash("Product not found.")
        return redirect('/product')




@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'username' not in session:
        flash("Please log in to view your cart or checkout.", "warning")
        return redirect('/login')  

    cart_items = Cart.query.all()

    if not cart_items:
        flash("Your cart is empty.", "warning")
        return redirect('/product')

    total_price = sum(item.price for item in cart_items)

    if request.method == 'POST':
        payment_method = request.form.get('payment_method')

        if not payment_method:
            flash("Please select a payment method.", "danger")
            return render_template('order.html', cart_items=cart_items, total_price=total_price)

        for item in cart_items:
            new_order = Order(
                product_id=item.product_id,
                name=item.name,
                price=item.price,
                description=item.description,
                status='pending',
                payment_method=payment_method,
                username=session['username']
            )
            db.session.add(new_order)

        db.session.commit()
        Cart.query.delete()
        db.session.commit()

        flash("Order placed successfully!", "success")
        return redirect(f'/my_order/{session["username"]}')

    return render_template('order.html', cart_items=cart_items, total_price=total_price)



@app.route('/order', methods=['GET', 'POST'])
def order_page():
    if 'username' not in session:
        flash("Please log in.")
        return redirect('/login')

    if request.method == 'POST':
        # When Final Pay button is clicked
        payment_method = request.form.get('payment_method')
        if not payment_method:
            flash("Please select a payment method.")
            return redirect('/order')

        new_order = Order(
            name=session.get('product_name'),
            price=session.get('product_price'),
            description=session.get('product_description'),
            payment_method=payment_method,
            status='Pending',
            username=session['username']
        )
        db.session.add(new_order)
        db.session.commit()

        return redirect(f'/my_order/{session["username"]}')

    # GET request: Show order details
    name = session.get('product_name')
    price = session.get('product_price')
    description = session.get('product_description')

    if not all([name, price, description]):
        flash("No product selected.")
        return redirect('/product')

    return render_template('order.html', name=name, price=price, description=description)





@app.route('/my_order/<username>')
def my_orders(username):
    orders = Order.query.filter_by(username=username).all()

    if orders:
        
        return render_template('my_order.html', orders=orders, name=username)
    else:
        flash(f"No orders found for {username}.")
        return redirect('/product')



if __name__ == '__main__':
    print("start")
    with app.app_context():
        db.create_all()
    app.run(debug=True)