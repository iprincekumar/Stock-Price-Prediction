import pandas as pd
import numpy as np
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
from sklearn.preprocessing import MinMaxScaler
from keras.models import Sequential
from keras.layers import Dense, LSTM

# Load the dataset (update the path accordingly)
df = pd.read_excel('data.xlsx', sheet_name=None)  # Ensure the path is correct for your file

# Closing times for each company (example)
closing_times = {
    'AAPL': '4:00 PM',
    'MSFT': '4:30 PM',
    'AMZN': '5:00 PM',
    'GOOGL': '3:45 PM',
    'TSLA': '4:15 PM',
    'META': '4:00 PM',
    'NVDA': '4:00 PM',
    'NFLX': '3:30 PM',
    'INTC': '5:00 PM',
    'IBM': '4:00 PM'
}

# Assign different colors for each company
company_colors = {
    'AAPL': 'blue',
    'MSFT': 'green',
    'AMZN': 'orange',
    'GOOGL': 'purple',
    'TSLA': 'red',
    'META': 'brown',
    'NVDA': 'pink',
    'NFLX': 'cyan',
    'INTC': 'yellow',
    'IBM': 'magenta'
}

# Initialize Dash app
app = Dash(__name__)  # Use double underscores

# Create a figure for interactive plot with hover details
def create_stock_figure(selected_tickers):
    traces = []

    for ticker in selected_tickers:
        data = df[ticker]
        # Calculate moving averages
        data['50_MA'] = data['Close'].rolling(window=50).mean()
        data['200_MA'] = data['Close'].rolling(window=200).mean()

        # Actual prices hover text
        hover_actual = [
            f"Date: {str(data.index[i])}<br>Close: {data['Close'][i]:.2f}<br>Volume: {data['Volume'][i]:,}<br>"
            f"High: {data['High'][i]:.2f}<br>Low: {data['Low'][i]:.2f}<br>"
            f"50-day MA: {data['50_MA'][i]:.2f}<br>200-day MA: {data['200_MA'][i]:.2f}<br>"
            f"Closing Time: {closing_times.get(ticker, '5:00 PM')}"
            for i in range(len(data))
        ]

        traces.append(go.Scatter(
            x=data.index, 
            y=data['Close'], 
            mode='lines', 
            name=f'{ticker} Prices',
            line=dict(color=company_colors[ticker]),  # Different colors for each company
            hoverinfo='text',
            hovertext=hover_actual
        ))

    layout = go.Layout(
        title='Stock Prices',
        xaxis={'title': 'Date'},
        yaxis={'title': 'Closing Price'},
        hovermode='x',
        margin={'l': 50, 'r': 50, 't': 50, 'b': 50},
        height=600  # Adjust the height of the graph for better clarity
    )
    return go.Figure(data=traces, layout=layout)

# Define app layout with improved design and checkboxes
app.layout = html.Div(children=[
    html.H1(
        children='Stock Price Prediction and Market Trend Forecasting',
        style={
            'textAlign': 'center',
            'color': 'red',
            'padding-top': '20px',
            'padding-bottom': '20px'
        }
    ),
    
    html.Div(
        children=[
            dcc.Checklist(
                id='company-checklist',
                options=[{'label': ticker, 'value': ticker} for ticker in df.keys()],
                value=['AAPL'],  # Default selected companies
                inline=True,
                style={'margin': '0 auto', 'padding-bottom': '20px', 'textAlign': 'center','color':'black'}
            )
        ]
    ),
    
    dcc.Graph(id='stock-graph', style={'padding': '20px'})
])

# Callback to update the graph based on selected companies
@app.callback(
    Output('stock-graph', 'figure'),
    [Input('company-checklist', 'value')]
)
def update_graph(selected_tickers):
    if not selected_tickers:
        return create_stock_figure([])  # Return empty figure if no company is selected

    return create_stock_figure(selected_tickers)

# Run the Dash app on a different port
if __name__ == '__main__':  # Use double underscores
    app.run_server(debug=True, port=3030)  # Use a different port
