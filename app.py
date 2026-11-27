from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import mysql.connector

app = Flask(__name__)
app.secret_key = "atelie_iris_chave_secreta"


def conectar_banco():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="senai105",
        database="atelie_iris"
    )


@app.route("/")
def inicio():
    return render_template("forms.html")


@app.route("/salvar_cliente", methods=["POST"])
def salvar_cliente():
    return redirect(url_for("home"))


@app.route("/home")
def home():
    return render_template("index.html")

@app.route("/pedidos", methods=["GET", "POST"])
def pedidos():
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM pedidos")
        lista_pedidos = cursor.fetchall()
        return render_template("pedidos.html", pedidos=lista_pedidos)
    finally:
        cursor.close()
        conexao.close()

@app.route("/detalhes/<int:produto_id>")
def detalhes_vestido(produto_id):

    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM produto WHERE produto_id = %s",
            (produto_id,)
        )

        vestido = cursor.fetchone()

        if not vestido:
            flash("Vestido não encontrado.")
            return redirect(url_for("home"))

        return render_template(
            "detalhes_vestido.html",
            vestido=vestido
        )

    finally:
        cursor.close()
        conexao.close()

@app.route("/adicionar_carrinho", methods=["POST"])
def adicionar_carrinho():
    ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        produto_id = request.form.get("produto_id")
        modelo = request.form.get("modelo")

        if produto_id:
            cursor.execute(
                "SELECT produto_id, modelo, valor FROM produto WHERE produto_id = %s",
                (produto_id,)
            )
        elif modelo:
            cursor.execute(
                "SELECT produto_id, modelo, valor FROM produto WHERE modelo = %s LIMIT 1",
                (modelo,)
            )
        else:
            if ajax:
                return jsonify(success=False, message="Vestido não identificado."), 400

            flash("Não foi possível identificar o vestido.")
            return redirect(request.referrer or url_for("home"))

        produto = cursor.fetchone()

        if not produto:
            if ajax:
                return jsonify(
                    success=False,
                    message="Vestido não encontrado no banco de dados."
                ), 404

            flash("Esse vestido não foi encontrado.")
            return redirect(request.referrer or url_for("home"))

        nome = produto["modelo"]
        preco = produto["valor"]

        cursor.execute(
            "SELECT id, quantidade FROM carrinho WHERE produto = %s AND preco = %s LIMIT 1",
            (nome, preco)
        )

        item_existente = cursor.fetchone()

        if item_existente:
            cursor.execute(
                "UPDATE carrinho SET quantidade = quantidade + 1 WHERE id = %s",
                (item_existente["id"],)
            )
        else:
            cursor.execute(
                "INSERT INTO carrinho (produto, preco, quantidade) VALUES (%s, %s, %s)",
                (nome, preco, 1)
            )

        conexao.commit()

        if ajax:
            return jsonify(
                success=True,
                message="Vestido adicionado ao carrinho!"
            )

        flash("Vestido adicionado ao carrinho!")

    except mysql.connector.Error as erro:
        conexao.rollback()

        if ajax:
            return jsonify(
                success=False,
                message=f"Erro ao adicionar ao carrinho: {erro}"
            ), 500

        flash(f"Erro ao adicionar ao carrinho: {erro}")

    finally:
        cursor.close()
        conexao.close()

    return redirect(request.referrer or url_for("home"))



@app.route("/carrinho")
def carrinho():
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT id, produto, preco, quantidade
            FROM carrinho
            ORDER BY id DESC
            """
        )

        itens = cursor.fetchall()

        total = sum(
            item["preco"] * item["quantidade"]
            for item in itens
        )

        return render_template(
            "carrinho.html",
            itens=itens,
            total=total
        )

    finally:
        cursor.close()
        conexao.close()


@app.route("/remover_carrinho/<int:item_id>", methods=["POST"])
def remover_carrinho(item_id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute(
            "DELETE FROM carrinho WHERE id = %s",
            (item_id,)
        )
        conexao.commit()

    finally:
        cursor.close()
        conexao.close()

    return redirect(request.referrer or url_for("home"))


@app.route("/limpar_carrinho", methods=["POST"])
def limpar_carrinho():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("DELETE FROM carrinho")
        conexao.commit()

    finally:
        cursor.close()
        conexao.close()

    return redirect(url_for("carrinho"))


@app.route("/debutante")
def debutante():
    return render_template("debutante.html")


@app.route("/noiva")
def noiva():
    return render_template("noiva.html")


@app.route("/festa")
def festa():
    return render_template("festa.html")


if __name__ == "__main__":
    app.run(debug=True)
