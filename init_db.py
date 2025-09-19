from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Product, Location, ProductMovement
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Routes for Products
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/products')
def list_products():
    products = Product.query.all()
    return render_template('products/list.html', products=products)

@app.route('/products/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        product_id = request.form['product_id']
        name = request.form['name']
        description = request.form['description']
        
        product = Product(product_id=product_id, name=name, description=description)
        db.session.add(product)
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('list_products'))
    
    return render_template('products/add.html')

@app.route('/products/edit/<product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form['name']
        product.description = request.form['description']
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('list_products'))
    
    return render_template('products/edit.html', product=product)

@app.route('/products/view/<product_id>')
def view_product(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('products/view.html', product=product)

# Routes for Locations
@app.route('/locations')
def list_locations():
    locations = Location.query.all()
    return render_template('locations/list.html', locations=locations)

@app.route('/locations/add', methods=['GET', 'POST'])
def add_location():
    if request.method == 'POST':
        location_id = request.form['location_id']
        name = request.form['name']
        description = request.form['description']
        
        location = Location(location_id=location_id, name=name, description=description)
        db.session.add(location)
        db.session.commit()
        flash('Location added successfully!', 'success')
        return redirect(url_for('list_locations'))
    
    return render_template('locations/add.html')

@app.route('/locations/edit/<location_id>', methods=['GET', 'POST'])
def edit_location(location_id):
    location = Location.query.get_or_404(location_id)
    
    if request.method == 'POST':
        location.name = request.form['name']
        location.description = request.form['description']
        
        db.session.commit()
        flash('Location updated successfully!', 'success')
        return redirect(url_for('list_locations'))
    
    return render_template('locations/edit.html', location=location)

@app.route('/locations/view/<location_id>')
def view_location(location_id):
    location = Location.query.get_or_404(location_id)
    return render_template('locations/view.html', location=location)

# Routes for ProductMovements
@app.route('/movements')
def list_movements():
    movements = ProductMovement.query.order_by(ProductMovement.timestamp.desc()).all()
    return render_template('movements/list.html', movements=movements)

@app.route('/movements/add', methods=['GET', 'POST'])
def add_movement():
    if request.method == 'POST':
        movement_id = request.form['movement_id']
        from_location = request.form['from_location'] if request.form['from_location'] else None
        to_location = request.form['to_location'] if request.form['to_location'] else None
        product_id = request.form['product_id']
        qty = int(request.form['qty'])
        
        # Validate that at least one of from_location or to_location is provided
        if not from_location and not to_location:
            flash('Either from location or to location must be provided!', 'danger')
            return render_template('movements/add.html', 
                                  products=Product.query.all(), 
                                  locations=Location.query.all())
        
        movement = ProductMovement(
            movement_id=movement_id,
            from_location=from_location,
            to_location=to_location,
            product_id=product_id,
            qty=qty
        )
        db.session.add(movement)
        db.session.commit()
        flash('Product movement added successfully!', 'success')
        return redirect(url_for('list_movements'))
    
    products = Product.query.all()
    locations = Location.query.all()
    return render_template('movements/add.html', products=products, locations=locations)

@app.route('/movements/edit/<movement_id>', methods=['GET', 'POST'])
def edit_movement(movement_id):
    movement = ProductMovement.query.get_or_404(movement_id)
    
    if request.method == 'POST':
        movement.from_location = request.form['from_location'] if request.form['from_location'] else None
        movement.to_location = request.form['to_location'] if request.form['to_location'] else None
        movement.product_id = request.form['product_id']
        movement.qty = int(request.form['qty'])
        
        # Validate that at least one of from_location or to_location is provided
        if not movement.from_location and not movement.to_location:
            flash('Either from location or to location must be provided!', 'danger')
            return render_template('movements/edit.html', 
                                  movement=movement,
                                  products=Product.query.all(), 
                                  locations=Location.query.all())
        
        db.session.commit()
        flash('Product movement updated successfully!', 'success')
        return redirect(url_for('list_movements'))
    
    products = Product.query.all()
    locations = Location.query.all()
    return render_template('movements/edit.html', movement=movement, products=products, locations=locations)

@app.route('/movements/view/<movement_id>')
def view_movement(movement_id):
    movement = ProductMovement.query.get_or_404(movement_id)
    return render_template('movements/view.html', movement=movement)

# Report Route
@app.route('/report')
def report():
    # Get all products and locations
    products = Product.query.all()
    locations = Location.query.all()
    
    # Initialize a dictionary to store balances
    balances = {}
    
    # Initialize balances for all product-location combinations to 0
    for product in products:
        balances[product.product_id] = {}
        for location in locations:
            balances[product.product_id][location.location_id] = 0
    
    # Calculate balances based on movements
    movements = ProductMovement.query.all()
    for movement in movements:
        product_id = movement.product_id
        
        # If from_location is provided, decrease the balance
        if movement.from_location:
            balances[product_id][movement.from_location] -= movement.qty
        
        # If to_location is provided, increase the balance
        if movement.to_location:
            balances[product_id][movement.to_location] += movement.qty
    
    # Prepare data for the report view
    report_data = []
    for product in products:
        for location in locations:
            qty = balances[product.product_id][location.location_id]
            # Only include non-zero quantities
            if qty != 0:
                report_data.append({
                    'product_id': product.product_id,
                    'product_name': product.name,
                    'location_id': location.location_id,
                    'location_name': location.name,
                    'qty': qty
                })
    
    return render_template('report.html', report_data=report_data)

# Initialize the database
def create_tables():
    with app.app_context():
        db.create_all()

# Call this function when the app starts
create_tables()

if __name__ == '__main__':
    app.run(debug=True)