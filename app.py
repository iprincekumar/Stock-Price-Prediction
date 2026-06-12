import pandas as pd
import numpy as np
from flask import Flask, render_template
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
from sklearn.preprocessing import MinMaxScaler
from keras.models import Sequential
from keras.layers import Dense, LSTM

# Create Flask app
server = Flask(__name__)

# Create Dash app and pass the Flask server instance
app = Dash(__name__, server=server, url_base_pathname='/dashboard/')


# Load the dataset (update the path accordingly)
df = pd.read_excel('stock_data_new.xlsx', sheet_name=None)  # Load all sheets (multiple companies)

# Closing times for each company
closing_times = {
    'AAPL': '4:00 PM', 'MSFT': '4:30 PM', 'AMZN': '5:00 PM',
    'GOOGL': '3:45 PM', 'TSLA': '4:15 PM', 'META': '4:00 PM',
    'NVDA': '4:00 PM', 'NFLX': '3:30 PM', 'INTC': '5:00 PM', 'IBM': '4:00 PM'
}

# Assign colors for each company
company_colors = {
    'AAPL': 'blue', 'MSFT': 'green', 'AMZN': 'orange',
    'GOOGL': 'purple', 'TSLA': 'red', 'META': 'brown',
    'NVDA': 'pink', 'NFLX': 'cyan', 'INTC': 'yellow', 'IBM': 'magenta'
}

# Function to preprocess data for LSTM
def preprocess_data_for_lstm(data):
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_data = scaler.fit_transform(data['Close'].values.reshape(-1, 1))

    train_size = int(len(scaled_data) * 0.8)
    train_data = scaled_data[:train_size]

    def create_dataset(data, time_step=60):
        X, y = [], []
        for i in range(len(data) - time_step):
            X.append(data[i:i+time_step])
            y.append(data[i+time_step])
        return np.array(X), np.array(y)

    X_train, y_train = create_dataset(train_data)
    X_train = np.reshape(X_train, (X_train.shape[0], X_train.shape[1], 1))

    return X_train, y_train, scaler, scaled_data, train_size

# Function to build and train LSTM model
def build_lstm_model(X_train, y_train):
    model = Sequential()
    model.add(LSTM(50, return_sequences=True, input_shape=(X_train.shape[1], 1)))
    model.add(LSTM(50, return_sequences=False))
    model.add(Dense(25))
    model.add(Dense(1))
    model.compile(optimizer='adam', loss='mean_squared_error')
    model.fit(X_train, y_train, batch_size=64, epochs=5, verbose=1)
    return model

# Function to forecast future trends
def forecast_future_trend(data, model, scaler, scaled_data, train_size, time_step=60, future_days=30):
    test_data = scaled_data[train_size - time_step:, :]
    X_test, _ = preprocess_data_for_lstm(data)[:2]
    X_test = np.reshape(X_test, (X_test.shape[0], X_test.shape[1], 1))
    predictions = model.predict(X_test)
    predictions = scaler.inverse_transform(predictions)

    last_sequence = scaled_data[-time_step:]
    future_predictions = []

    for _ in range(future_days):
        next_pred = model.predict(last_sequence.reshape(1, time_step, 1))
        future_predictions.append(next_pred[0][0])
        last_sequence = np.vstack((last_sequence[1:], next_pred))

    future_predictions = scaler.inverse_transform(np.array(future_predictions).reshape(-1, 1))
    future_dates = pd.date_range(data.index[-1], periods=future_days + 1, freq='B')[1:]

    return predictions, future_predictions, future_dates

# Function to create stock figure with predictions and forecast


def create_stock_figure_with_forecast(ticker, data, predictions, future_predictions, future_dates):
    closing_time = closing_times.get(ticker, '5:00 PM')  # Get closing time for the company
    
    # Calculate moving averages
    data['50_MA'] = data['Close'].rolling(window=50).mean()
    data['200_MA'] = data['Close'].rolling(window=200).mean()

    # Enhanced hover text for actual prices
    hover_actual = [
    f"<b>Date:</b> {data.index[i].strftime('%Y-%m-%d')}<br>"
    f"<b>Open:</b> ${data['Open'][i]:.2f}<br>"
    f"<b>Close:</b> ${data['Close'][i]:.2f}<br>"
    f"<b>Volume:</b> {data['Volume'][i]:,}<br>"
    f"<b>High:</b> ${data['High'][i]:.2f}<br>"
    f"<b>Low:</b> ${data['Low'][i]:.2f}<br>"
    f"<b>50-day MA:</b> ${data['50_MA'][i]:.2f}<br>"
    f"<b>200-day MA:</b> ${data['200_MA'][i]:.2f}<br>"
    f"<b>Closing Time:</b> {closing_times.get(ticker, 'N/A')}"
    for i in range(len(data))
]



    # Actual prices trace
    trace_actual = go.Scatter(
        x=data.index, 
        y=data['Close'], 
        mode='lines',
        name=f'{ticker} Prices', 
        line=dict(color=company_colors[ticker]),
        hoverinfo='text', 
        hovertext=hover_actual,
        opacity=0.8
    )

    # Predictions trace
    trace_predictions = go.Scatter(
        x=data.index[-len(predictions):], 
        y=predictions.flatten(), 
        mode='lines',
        name=f'{ticker} Predicted Prices', 
        line=dict(color='orange', dash='dash'),
        hoverinfo='text',  
        hovertext=[
            f"<b>Date:</b> {str(data.index[-len(predictions) + i])}<br>"
            f"<b>Predicted Close:</b> ${predictions[i][0]:.2f}<br>"
            for i in range(len(predictions))
        ]
    )

    # Future forecast trace
    trace_future = go.Scatter(
        x=future_dates, 
        y=future_predictions.flatten(), 
        mode='lines',
        name=f'{ticker} Forecast', 
        line=dict(color='red', dash='dot'),
        hoverinfo='text',  
        hovertext=[
            f"<b>Future Date:</b> {future_dates[i]}<br>"
            f"<b>Forecasted Close:</b> ${future_predictions[i][0]:.2f}<br>"
            for i in range(len(future_predictions))
        ]
    )

    # Moving averages traces
    trace_50_MA = go.Scatter(
        x=data.index, 
        y=data['50_MA'], 
        mode='lines', 
        name='50-day MA', 
        line=dict(color='blue', dash='dash'),
        hoverinfo='text',  
        hovertext=[
            f"<b>Date:</b> {str(data.index[i])}<br>"
            f"<b>50-day MA:</b> ${data['50_MA'][i]:.2f}<br>"
            for i in range(len(data))
        ]
    )
    
    trace_200_MA = go.Scatter(
        x=data.index, 
        y=data['200_MA'], 
        mode='lines', 
        name='200-day MA', 
        line=dict(color='green', dash='dash'),
        hoverinfo='text',  
        hovertext=[
            f"<b>Date:</b> {str(data.index[i])}<br>"
            f"<b>200-day MA:</b> ${data['200_MA'][i]:.2f}<br>"
            for i in range(len(data))
        ]
    )

    # Layout configuration
    layout = go.Layout(
        title=f'{ticker} Stock Prices with Forecast',
        xaxis={'title': 'Date'},
        yaxis={'title': 'Price'},
        hovermode='closest',
        template='plotly_white'
    )

    return go.Figure(data=[trace_actual, trace_predictions, trace_future, trace_50_MA, trace_200_MA], layout=layout)

# Dropdown options for companies
dropdown_options = [{'label': ticker, 'value': ticker} for ticker in df.keys()]

# Callback to update the graph
@app.callback(
    Output('stock-graph', 'figure'),
    [Input('company-dropdown', 'value')]
)
def update_graph(selected_ticker):
    if not selected_ticker:
        return {}
    
    data = df[selected_ticker]
    if 'Date' in data.columns:
        data['Date'] = pd.to_datetime(data['Date'])
        data.set_index('Date', inplace=True)

    X_train, y_train, scaler, scaled_data, train_size = preprocess_data_for_lstm(data)
    lstm_model = build_lstm_model(X_train, y_train)
    predictions, future_predictions, future_dates = forecast_future_trend(data, lstm_model, scaler, scaled_data, train_size)

    return create_stock_figure_with_forecast(selected_ticker, data, predictions, future_predictions, future_dates)

# Dash app layout
app.layout = html.Div(children=[
    html.H1('Stock Price Prediction and Market Trend Forecasting', style={'textAlign': 'center', 'color': 'red'}),
    dcc.Dropdown(id='company-dropdown', options=dropdown_options, value='AAPL', clearable=False, style={'width': '50%', 'margin': '0 auto'}),
    dcc.Graph(id='stock-graph')
])

from flask import Flask, render_template

app = Flask(__name__)
# Flask route for homepage
@server.route('/')
def home():
    return render_template('index.html')
# Flask route for the About page
@server.route('/about')
def about():
    return render_template('about.html')

# Flask route for the Contact page
@server.route('/contact')
def contact():
    return render_template('contact.html')

# Flask route for dashboard (which will render inde1.html)
@server.route('/inde1.html')
def inde1():
    return render_template('inde1.html')

if __name__ == '__main__':
    server.run(debug=True, port=3020)


