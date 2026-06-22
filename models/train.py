import pandas as pd
import torch
from torch.utils.data import TensorDataset, DataLoader
from torch import optim, nn
from models.model import SimpleMLP
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split

CSV = 'russian_news_clean.csv'

def featurize(texts, max_features=5000):
    vec = TfidfVectorizer(max_features=max_features)
    X = vec.fit_transform(texts)
    return X, vec

def main():
    df = pd.read_csv(CSV)
    # For prototype, predict click proxy = random / use title length
    df['click'] = (df['title'].fillna('').str.len() > 50).astype(int)
    X_sparse, vec = featurize(df['title'].fillna(''))
    X = X_sparse.toarray().astype('float32')
    y = df['click'].values.astype('float32')
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2)

    device = torch.device('cpu')
    model = SimpleMLP(X.shape[1])
    model.to(device)
    opt = optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.BCELoss()

    train_ds = TensorDataset(torch.from_numpy(X_train), torch.from_numpy(y_train))
    loader = DataLoader(train_ds, batch_size=64, shuffle=True)

    for epoch in range(3):
        model.train()
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            preds = model(xb)
            loss = loss_fn(preds, yb)
            opt.zero_grad(); loss.backward(); opt.step()
        print(f'Epoch {epoch} done')

    torch.save(model.state_dict(), 'models/local_mlp.pth')
    print('Model saved to models/local_mlp.pth')

if __name__ == '__main__':
    main()