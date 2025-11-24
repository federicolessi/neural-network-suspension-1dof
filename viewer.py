import dash
from dash import dcc, html, Input, Output, State
import pandas as pd
import plotly.express as px
import base64
import io

# Evita errori sui componenti creati dopo il caricamento
app = dash.Dash(__name__, suppress_callback_exceptions=True)

app.layout = html.Div([
    html.H1("Plot CSV con Plotly", style={"textAlign": "center"}),

    # Upload file CSV
    dcc.Upload(
        id="upload-data",
        children=html.Div([
            "Trascina qui il file CSV o ",
            html.A("selezionalo")
        ]),
        style={
            "width": "50%",
            "margin": "auto",
            "padding": "20px",
            "borderWidth": "2px",
            "borderStyle": "dashed",
            "borderRadius": "5px",
            "textAlign": "center",
            "marginBottom": "20px"
        },
        multiple=False
    ),

    # Mostra nome file
    html.Div(id="file-name", style={"textAlign": "center", "marginBottom": "20px", "fontWeight": "bold"}),

    # Selettori X e Y
    html.Div(id="x-column-container", style={"width": "50%", "margin": "auto"}),
    html.Div(id="y-column-container", style={"width": "50%", "margin": "auto"}),

    # Controlli moltiplicazione colonna
    html.Div(id="multiply-column-container", style={"width": "50%", "margin": "auto", "marginTop": "20px"}),

    # Grafico
    dcc.Graph(id="graph-output",style={"height": "70vh", "width": "90vw"}),

    # Dati in memoria
    dcc.Store(id="stored-data")
])


def parse_contents(contents):
    """Legge il CSV caricato e lo converte in DataFrame"""
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)
    df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
    return df


# === Callback 1: Dopo upload, crea selettori e salva dati ===
@app.callback(
    Output("file-name", "children"),
    Output("x-column-container", "children"),
    Output("y-column-container", "children"),
    Output("multiply-column-container", "children"),
    Output("stored-data", "data"),
    Input("upload-data", "contents"),
    State("upload-data", "filename")
)
def update_selectors(contents, filename):
    if contents is None:
        return "", None, None, None, None

    df = parse_contents(contents)
    col_options = [{"label": col, "value": col} for col in df.columns]

    x_dropdown = dcc.Dropdown(
        id="x-column",
        options=col_options,
        value=df.columns[0],
        placeholder="Seleziona la colonna X"
    )

    y_dropdown = dcc.Dropdown(
        id="y-columns",
        options=col_options,
        multi=True,
        value=list(df.columns[1:]),
        placeholder="Seleziona le colonne Y"
    )

    multiply_controls = html.Div([
        html.Label("Colonna da moltiplicare:"),
        dcc.Dropdown(id="multiply-column", options=col_options, placeholder="Seleziona colonna"),
        html.Label("Fattore di moltiplicazione:"),
        dcc.Input(id="multiply-factor", type="number", placeholder="Inserisci fattore"),
        html.Button("Applica", id="apply-multiply", n_clicks=0)
    ], style={"marginTop": "10px"})

    return f"File caricato: {filename}", x_dropdown, y_dropdown, multiply_controls, df.to_dict("records")


# === Callback 2: Applica moltiplicazione ===
@app.callback(
    Output("stored-data", "data", allow_duplicate=True),
    Input("apply-multiply", "n_clicks"),
    State("multiply-column", "value"),
    State("multiply-factor", "value"),
    State("stored-data", "data"),
    prevent_initial_call=True
)
def multiply_column(n_clicks, column, factor, data):
    if not data or not column or factor is None:
        return data

    df = pd.DataFrame(data)

    # Solo se colonna numerica
    if pd.api.types.is_numeric_dtype(df[column]):
        df[column] = df[column] * factor
    else:
        # Prova a convertire in numerico (ignora errori)
        df[column] = pd.to_numeric(df[column], errors="coerce") * factor

    return df.to_dict("records")


# === Callback 3: Aggiorna grafico ===
@app.callback(
    Output("graph-output", "figure"),
    Input("x-column", "value"),
    Input("y-columns", "value"),
    State("stored-data", "data")
)
def update_graph(x_col, y_cols, data):
    if not data or not x_col or not y_cols:
        return px.scatter()

    df = pd.DataFrame(data)
    fig = px.line(df, x=x_col, y=y_cols, markers=True, title="Grafico dal CSV")
    return fig


if __name__ == "__main__":
    app.run(debug=True)  
