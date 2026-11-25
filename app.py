from flask import Flask, render_template, request, redirect, session
from flask import send_file
from reportlab.pdfgen import canvas
import io
import pymysql

app = Flask(__name__)
app.secret_key = "inventario_naturista"


# Conexion MariaDB
def conexion():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="tienda_naturista",
        cursorclass=pymysql.cursors.DictCursor
    )


# ----------------------------
# LOGIN
# ----------------------------

@app.route('/')
def inicio():

    if 'usuario' in session:
        return redirect('/dashboard')

    return render_template('login.html')


@app.route('/login', methods=['POST'])
def login():

    usuario = request.form['usuario']
    password = request.form['password']

    con = conexion()
    cur = con.cursor()

    sql = """
    SELECT *
    FROM usuarios
    WHERE nombre=%s
    AND password=%s
    """

    cur.execute(sql, (usuario, password))

    datos = cur.fetchone()

    con.close()

    if datos:

        session['usuario'] = datos['nombre']
        session['rol'] = datos['rol']

        return redirect('/dashboard')

    return render_template(
        'login.html',
        mensaje='Usuario o contraseña incorrectos'
    )


@app.route('/dashboard')
def dashboard():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    # ----------------------------
    # TOTAL CATEGORIAS
    # ----------------------------

    cur.execute("""
        SELECT COUNT(*) AS total
        FROM categorias
    """)

    total_categorias = cur.fetchone()['total']


    # ----------------------------
    # TOTAL PRODUCTOS
    # ----------------------------

    cur.execute("""
        SELECT COUNT(*) AS total
        FROM productos
        WHERE estado = 1
    """)

    total_productos = cur.fetchone()['total']


    # ----------------------------
    # TOTAL PROVEEDORES
    # ----------------------------

    cur.execute("""
        SELECT COUNT(*) AS total
        FROM proveedores
    """)

    total_proveedores = cur.fetchone()['total']


    # ----------------------------
    # TOTAL LOTES
    # ----------------------------

    cur.execute("""
        SELECT COUNT(*) AS total
        FROM lotes
        WHERE cantidad_disponible > 0
    """)

    total_lotes = cur.fetchone()['total']


    # ----------------------------
    # LOTES VENCIDOS
    # ----------------------------

    cur.execute("""
        SELECT COUNT(*) AS total
        FROM lotes
        WHERE fecha_vencimiento < CURDATE()
        AND cantidad_disponible > 0
    """)

    total_vencidos = cur.fetchone()['total']


    # ----------------------------
    # LOTES PROXIMOS A VENCER
    # ----------------------------

    cur.execute("""
        SELECT COUNT(*) AS total
        FROM lotes
        WHERE fecha_vencimiento >= CURDATE()
        AND fecha_vencimiento <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        AND cantidad_disponible > 0
    """)

    total_proximos = cur.fetchone()['total']


    con.close()


    return render_template(
        'dashboard.html',
        usuario=session['usuario'],
        rol=session['rol'],
        total_categorias=total_categorias,
        total_productos=total_productos,
        total_proveedores=total_proveedores,
        total_lotes=total_lotes,
        total_vencidos=total_vencidos,
        total_proximos=total_proximos
    )

    
# ----------------------------------
# CATEGORIAS
# ----------------------------------

@app.route('/categorias')
def categorias():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT *
        FROM categorias
        ORDER BY id_categoria
    """)

    categorias = cur.fetchall()

    con.close()

    return render_template(
        'categorias.html',
        categorias=categorias
    )
    
@app.route('/guardar_categoria', methods=['POST'])
def guardar_categoria():

    nombre = request.form['nombre']
    descripcion = request.form['descripcion']

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        INSERT INTO categorias
        (nombre, descripcion)
        VALUES
        (%s, %s)
    """, (nombre, descripcion))

    con.commit()
    con.close()

    return redirect('/categorias')

# ----------------------------------
# PRODUCTOS
# ----------------------------------

@app.route('/productos')
def productos():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT p.*,
           c.nombre as categoria
            FROM productos p
            LEFT JOIN categorias c
            ON p.id_categoria = c.id_categoria
            WHERE p.estado = 1
            ORDER BY p.id_producto
        """)


    productos = cur.fetchall()

    cur.execute("""
        SELECT *
        FROM categorias
        ORDER BY nombre
    """)

    categorias = cur.fetchall()

    con.close()

    return render_template(
        'productos.html',
        productos=productos,
        categorias=categorias
    )


@app.route('/guardar_producto', methods=['POST'])
def guardar_producto():

    nombre = request.form['nombre']
    descripcion = request.form['descripcion']
    compra = request.form['precio_compra']
    venta = request.form['precio_venta']
    categoria = request.form['id_categoria']

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        INSERT INTO productos
        (
            nombre,
            descripcion,
            precio_compra,
            precio_venta,
            id_categoria
        )
        VALUES
        (%s,%s,%s,%s,%s)
    """,
    (
        nombre,
        descripcion,
        compra,
        venta,
        categoria
    ))

    con.commit()
    con.close()

    return redirect('/productos')    
    
    
# ----------------------------------
# PROVEEDORES
# ----------------------------------

@app.route('/proveedores')
def proveedores():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT *
        FROM proveedores
        ORDER BY id_proveedor
    """)

    proveedores = cur.fetchall()

    con.close()

    return render_template(
        'proveedores.html',
        proveedores=proveedores
    )


@app.route('/guardar_proveedor', methods=['POST'])
def guardar_proveedor():

    nombre = request.form['nombre']
    telefono = request.form['telefono']
    email = request.form['email']
    direccion = request.form['direccion']

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        INSERT INTO proveedores
        (
            nombre,
            telefono,
            email,
            direccion
        )
        VALUES
        (%s,%s,%s,%s)
    """,
    (
        nombre,
        telefono,
        email,
        direccion
    ))

    con.commit()
    con.close()

    return redirect('/proveedores')
    
    
# ----------------------------------
# INVENTARIO
# ----------------------------------

@app.route('/inventario')
def inventario():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT l.*,
               p.nombre AS producto
        FROM lotes l
        INNER JOIN productos p
        ON p.id_producto = l.id_producto
        ORDER BY l.id_lote
    """)

    lotes = cur.fetchall()

    cur.execute("""
        SELECT *
        FROM productos
        WHERE estado = 1
        ORDER BY nombre
    """)

    productos = cur.fetchall()

    con.close()

    return render_template(
        'inventario.html',
        lotes=lotes,
        productos=productos
    )


@app.route('/guardar_lote', methods=['POST'])
def guardar_lote():

    print("ENTRO A GUARDAR LOTE")

    producto = request.form['id_producto']
    fecha_ingreso = request.form['fecha_ingreso']
    fecha_vencimiento = request.form['fecha_vencimiento']
    cantidad = request.form['cantidad']

    con = conexion()
    cur = con.cursor()

    sql = """
    INSERT INTO lotes
    (
        id_producto,
        fecha_ingreso,
        fecha_vencimiento,
        cantidad_disponible
    )
    VALUES
    (%s,%s,%s,%s)
    """

    cur.execute(
        sql,
        (
            producto,
            fecha_ingreso,
            fecha_vencimiento,
            cantidad
        )
    )

    con.commit()

    print("LOTE GUARDADO")

    con.close()

    return redirect('/inventario')
    
    
# ----------------------------------
# REPORTE VENCIMIENTOS
# ----------------------------------

# ----------------------------------
# REPORTE VENCIMIENTOS
# ----------------------------------

@app.route('/vencimientos')
def vencimientos():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT
            p.nombre AS producto,
            l.fecha_vencimiento,
            l.cantidad_disponible,
            DATEDIFF(
                l.fecha_vencimiento,
                CURDATE()
            ) AS dias
        FROM lotes l
        INNER JOIN productos p
            ON p.id_producto = l.id_producto
        WHERE l.cantidad_disponible > 0
        ORDER BY l.fecha_vencimiento
    """)

    datos = cur.fetchall()

    con.close()

    return render_template(
        'vencimientos.html',
        datos=datos
    )

@app.route('/pdf_vencimientos')
def pdf_vencimientos():

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT
            p.nombre AS producto,
            l.fecha_vencimiento,
            l.cantidad_disponible,
            DATEDIFF(
                l.fecha_vencimiento,
                CURDATE()
            ) AS dias
        FROM lotes l
        INNER JOIN productos p
            ON p.id_producto = l.id_producto
        WHERE l.cantidad_disponible > 0
        ORDER BY l.fecha_vencimiento
    """)

    datos = cur.fetchall()

    con.close()

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer)

    pdf.setTitle("Reporte de Vencimientos")

    pdf.drawString(
        50,
        800,
        "Reporte de Vencimientos"
    )

    y = 760

    for item in datos:

        texto = (
            f"{item['producto']} | "
            f"{item['fecha_vencimiento']} | "
            f"Cantidad: {item['cantidad_disponible']}"
        )

        pdf.drawString(
            50,
            y,
            texto
        )

        y -= 20

        if y < 50:
            pdf.showPage()
            y = 800

    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="vencimientos.pdf",
        mimetype="application/pdf"
    )


@app.route('/editar_categoria/<int:id>')
def editar_categoria(id):

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT *
        FROM categorias
        WHERE id_categoria=%s
    """, (id,))

    categoria = cur.fetchone()

    con.close()

    return render_template(
        'editar_categoria.html',
        categoria=categoria
    )


@app.route('/actualizar', methods=['POST'])
def actualizar():

    print("ENTRO A ACTUALIZAR")

    id_categoria = request.form['id_categoria']
    nombre = request.form['nombre']
    descripcion = request.form['descripcion']

    print("ID:", id_categoria)
    print("NOMBRE:", nombre)
    print("DESCRIPCION:", descripcion)

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        UPDATE categorias
        SET nombre=%s,
            descripcion=%s
        WHERE id_categoria=%s
    """, (
        nombre,
        descripcion,
        id_categoria
    ))

    con.commit()
    con.close()

    print("ACTUALIZADO")

    return redirect('/categorias')

@app.route('/eliminar_categoria/<int:id>', methods=['POST'])
def eliminar_categoria(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        DELETE FROM categorias
        WHERE id_categoria=%s
    """, (id,))

    con.commit()
    con.close()

    return redirect('/categorias')
    
    
# ----------------------------------
# EDITAR PRODUCTO
# ----------------------------------

@app.route('/editar_producto/<int:id>')
def editar_producto(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT *
        FROM productos
        WHERE id_producto=%s
    """, (id,))

    producto = cur.fetchone()

    cur.execute("""
        SELECT *
        FROM categorias
        ORDER BY nombre
    """)

    categorias = cur.fetchall()

    con.close()

    if not producto:
        return "Producto no encontrado"

    return render_template(
        'editar_producto.html',
        producto=producto,
        categorias=categorias
    )


# ----------------------------------
# ACTUALIZAR PRODUCTO
# ----------------------------------

@app.route('/actualizar_producto', methods=['POST'])
def actualizar_producto():

    if 'usuario' not in session:
        return redirect('/')

    id_producto = request.form['id_producto']
    nombre = request.form['nombre']
    descripcion = request.form['descripcion']
    precio_compra = request.form['precio_compra']
    precio_venta = request.form['precio_venta']
    id_categoria = request.form['id_categoria']

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        UPDATE productos
        SET nombre=%s,
            descripcion=%s,
            precio_compra=%s,
            precio_venta=%s,
            id_categoria=%s
        WHERE id_producto=%s
    """,
    (
        nombre,
        descripcion,
        precio_compra,
        precio_venta,
        id_categoria,
        id_producto
    ))

    con.commit()
    con.close()

    return redirect('/productos')
    
# ----------------------------------
# DESACTIVAR PRODUCTO
# ----------------------------------

@app.route('/eliminar_producto/<int:id>', methods=['POST'])
def eliminar_producto(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        UPDATE productos
        SET estado=0
        WHERE id_producto=%s
    """, (id,))

    con.commit()
    con.close()

    return redirect('/productos')
    
    
# ----------------------------------
# EDITAR PROVEEDOR
# ----------------------------------

@app.route('/editar_proveedor/<int:id>')
def editar_proveedor(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT *
        FROM proveedores
        WHERE id_proveedor=%s
    """, (id,))

    proveedor = cur.fetchone()

    con.close()

    if not proveedor:
        return "Proveedor no encontrado"

    return render_template(
        'editar_proveedor.html',
        proveedor=proveedor
    )


# ----------------------------------
# ACTUALIZAR PROVEEDOR
# ----------------------------------

@app.route('/actualizar_proveedor', methods=['POST'])
def actualizar_proveedor():

    if 'usuario' not in session:
        return redirect('/')

    id_proveedor = request.form['id_proveedor']
    nombre = request.form['nombre']
    telefono = request.form['telefono']
    email = request.form['email']
    direccion = request.form['direccion']

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        UPDATE proveedores
        SET nombre=%s,
            telefono=%s,
            email=%s,
            direccion=%s
        WHERE id_proveedor=%s
    """,
    (
        nombre,
        telefono,
        email,
        direccion,
        id_proveedor
    ))

    con.commit()
    con.close()

    return redirect('/proveedores')
    
# ----------------------------------
# ELIMINAR PROVEEDOR
# ----------------------------------

@app.route('/eliminar_proveedor/<int:id>', methods=['POST'])
def eliminar_proveedor(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        DELETE FROM proveedores
        WHERE id_proveedor=%s
    """, (id,))

    con.commit()
    con.close()

    return redirect('/proveedores')


# ----------------------------------
# EDITAR LOTE
# ----------------------------------

@app.route('/editar_lote/<int:id>')
def editar_lote(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        SELECT *
        FROM lotes
        WHERE id_lote=%s
    """, (id,))

    lote = cur.fetchone()

    cur.execute("""
        SELECT *
        FROM productos
        WHERE estado=1
        ORDER BY nombre
    """)

    productos = cur.fetchall()

    con.close()

    if not lote:
        return "Lote no encontrado"

    return render_template(
        'editar_lote.html',
        lote=lote,
        productos=productos
    )


# ----------------------------------
# ACTUALIZAR LOTE
# ----------------------------------

@app.route('/actualizar_lote', methods=['POST'])
def actualizar_lote():

    if 'usuario' not in session:
        return redirect('/')

    id_lote = request.form['id_lote']
    id_producto = request.form['id_producto']
    fecha_ingreso = request.form['fecha_ingreso']
    fecha_vencimiento = request.form['fecha_vencimiento']
    cantidad = request.form['cantidad']

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        UPDATE lotes
        SET id_producto=%s,
            fecha_ingreso=%s,
            fecha_vencimiento=%s,
            cantidad_disponible=%s
        WHERE id_lote=%s
    """,
    (
        id_producto,
        fecha_ingreso,
        fecha_vencimiento,
        cantidad,
        id_lote
    ))

    con.commit()
    con.close()

    return redirect('/inventario')

# ----------------------------------
# ELIMINAR LOTE
# ----------------------------------

@app.route('/eliminar_lote/<int:id>', methods=['POST'])
def eliminar_lote(id):

    if 'usuario' not in session:
        return redirect('/')

    con = conexion()
    cur = con.cursor()

    cur.execute("""
        DELETE FROM lotes
        WHERE id_lote=%s
    """, (id,))

    con.commit()
    con.close()

    return redirect('/inventario')
    

@app.route('/logout')
def logout():

    session.clear()

    return redirect('/')


if __name__ == '__main__':
    app.run(debug=True)