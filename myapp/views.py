from django.shortcuts import render, redirect
import pickle
import os
import pandas as pd
from django.conf import settings
from django.contrib.auth import authenticate, login as auth_login

# Load trained ML model
model_path = os.path.join(settings.BASE_DIR,'model','best_model.pkl')

with open(model_path, 'rb') as file:
    model = pickle.load(file)


# Login page
def login(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None and user.is_active:

            auth_login(request, user)

            return redirect('predict')

        else:

            return render(request, 'login.html', {
                'error': 'Invalid username or password!'
            })

    return render(request, 'login.html')


# Home page
def home(request):
    return render(request, 'home.html')


# About page
def about(request):
    return render(request, 'about.html')


# Prediction page
def predict(request):

    if not request.user.is_authenticated:
        return redirect('login')

    if request.method == 'POST':

        csv_file = request.FILES.get('csv_file')

        if not csv_file:
            return render(request, 'predict.html', {
                'error': 'Please upload a CSV file.'
            })

        try:

            # Read uploaded CSV file
            df = pd.read_csv(csv_file)

            # Expected dataset columns
            expected_columns = (
                ['Time'] +
                [f'V{i}' for i in range(1, 29)] +
                ['Amount']
            )

            # Check missing columns
            missing = [
                col for col in expected_columns
                if col not in df.columns
            ]

            if missing:
                raise ValueError(
                    f'Missing columns in CSV: {missing}'
                )

            if df.empty:
                raise ValueError('The uploaded CSV file is empty.')

            # Select model input columns
            X = df[expected_columns]

            # Check numeric values
            X = X.apply(pd.to_numeric, errors='raise')

            # Predict transactions
            predictions = model.predict(X)

            # Store results
            results = []

            for index, prediction in enumerate(predictions):

                if prediction == 1:
                    status = 'FRAUDULENT'
                else:
                    status = 'LEGITIMATE'

                results.append({
                    'amount': df.iloc[index]['Amount'],
                    'status': status
                })

            # Count fraud and legitimate transactions
            fraud = sum(p == 1 for p in predictions)

            legitimate = sum(p == 0 for p in predictions)

            # Display prediction results
            return render(request, 'predict.html', {
                'results': results,
                'fraud': fraud,
                'legitimate': legitimate
            })

        except Exception as e:

            return render(request, 'predict.html', {
                'error': f'Prediction Error: {str(e)}'
            })

    return render(request, 'predict.html')