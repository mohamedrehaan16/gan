import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from model import ConditionalGenerator, ConditionalDiscriminator, weights_init
import os

# Check if CUDA is available
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def train_gan_with_labels(data_path, latent_dim=16, num_classes=8, epochs=800, batch_size=64):
    """
    Train Conditional GAN with NIH clinical reference data.
    Uses labeled demographic data for supervised conditional generation.
    """
    # Load data with labels
    df = pd.read_csv(data_path)
    features = torch.FloatTensor(df[['bpm', 'spo2', 'temp']].values).to(device)
    labels = torch.LongTensor(df['label'].values).to(device)
    
    print(f"Training data shape: {features.shape}")
    print(f"Number of demographics: {num_classes}")
    print(f"Training on device: {device}")
    
    # Model Setup
    generator = ConditionalGenerator(latent_dim, num_classes, output_dim=3).to(device)
    discriminator = ConditionalDiscriminator(input_dim=3, num_classes=num_classes).to(device)
    
    generator.apply(weights_init)
    discriminator.apply(weights_init)
    
    # Optimizers
    g_optimizer = optim.Adam(generator.parameters(), lr=0.0002, betas=(0.5, 0.999))
    d_optimizer = optim.Adam(discriminator.parameters(), lr=0.0002, betas=(0.5, 0.999))
    
    criterion = nn.BCELoss()
    
    g_losses = []
    d_losses = []
    
    print(f"\nStarting CGAN training with NIH data...")
    print(f"Epochs: {epochs}, Batch Size: {batch_size}\n")
    
    for epoch in range(epochs):
        epoch_g_loss = 0
        epoch_d_loss = 0
        num_batches = 0
        
        # Shuffle data
        indices = torch.randperm(len(features))
        features_shuffled = features[indices]
        labels_shuffled = labels[indices]
        
        for i in range(0, len(features), batch_size):
            real_data = features_shuffled[i:i+batch_size]
            real_labels = labels_shuffled[i:i+batch_size]
            
            if real_data.size(0) < 2:
                continue
            
            curr_batch_size = real_data.size(0)
            
            # --- Train Discriminator ---
            discriminator.zero_grad()
            
            # Real data with label smoothing
            label_real = torch.ones(curr_batch_size, 1).to(device) * 0.9
            output_real = discriminator(real_data, real_labels)
            d_loss_real = criterion(output_real, label_real)
            
            # Fake data
            z = torch.randn(curr_batch_size, latent_dim).to(device)
            # Use the same demographic labels for fake data
            fake_labels = real_labels
            fake_data = generator(z, fake_labels)
            
            label_fake = torch.zeros(curr_batch_size, 1).to(device)
            output_fake = discriminator(fake_data.detach(), fake_labels)
            d_loss_fake = criterion(output_fake, label_fake)
            
            d_loss = d_loss_real + d_loss_fake
            d_loss.backward()
            d_optimizer.step()
            
            # --- Train Generator ---
            generator.zero_grad()
            label_gen = torch.ones(curr_batch_size, 1).to(device)
            output_gen = discriminator(fake_data, fake_labels)
            g_loss = criterion(output_gen, label_gen)
            
            g_loss.backward()
            g_optimizer.step()
            
            epoch_g_loss += g_loss.item()
            epoch_d_loss += d_loss.item()
            num_batches += 1
        
        # Average losses for the epoch
        avg_g_loss = epoch_g_loss / num_batches
        avg_d_loss = epoch_d_loss / num_batches
        
        g_losses.append(avg_g_loss)
        d_losses.append(avg_d_loss)
        
        if epoch % 50 == 0 or epoch == epochs - 1:
            print(f"Epoch [{epoch}/{epochs}] | D Loss: {avg_d_loss:.4f} | G Loss: {avg_g_loss:.4f}")
    
    # Visualization of losses
    plt.figure(figsize=(12, 5))
    plt.plot(g_losses, label="Generator Loss", linewidth=2)
    plt.plot(d_losses, label="Discriminator Loss", linewidth=2)
    plt.xlabel("Epoch", fontsize=12)
    plt.ylabel("Loss", fontsize=12)
    plt.legend(fontsize=12)
    plt.title("NIH-Calibrated GAN Training Progress", fontsize=14, fontweight='bold')
    plt.grid(alpha=0.3)
    plt.savefig("d:/vidamuyarchi/training_loss_nih.png", dpi=150)
    print("\nTraining loss plot saved to training_loss_nih.png")
    
    # Save the model
    torch.save(generator.state_dict(), "d:/vidamuyarchi/generator_nih.pth")
    print("Model saved to generator_nih.pth")
    
    # Test generation for each demographic
    print("\n--- Testing Generation for Each Demographic ---")
    generator.eval()
    with torch.no_grad():
        for demographic_id in range(num_classes):
            z = torch.randn(5, latent_dim).to(device)
            test_labels = torch.full((5,), demographic_id, dtype=torch.long).to(device)
            samples = generator(z, test_labels).cpu().numpy()
            print(f"Demographic {demographic_id} sample range: "
                  f"BPM: [{samples[:, 0].min():.3f}, {samples[:, 0].max():.3f}], "
                  f"SpO2: [{samples[:, 1].min():.3f}, {samples[:, 1].max():.3f}], "
                  f"Temp: [{samples[:, 2].min():.3f}, {samples[:, 2].max():.3f}]")
    
    return generator

if __name__ == "__main__":
    train_gan_with_labels("d:/vidamuyarchi/nih_training_data.csv")
