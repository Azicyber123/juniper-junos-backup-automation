import keyring
import getpass

def setup_credentials():
    print("=== Juniper Backup Credential Setup ===\n")
    
    username = input("Enter device username (e.g. admin): ").strip()
    password = getpass.getpass("Enter device password: ")
    
    keyring.set_password("juniper_backup", username, password)
    
    print("\n--- Email Credentials ---")
    email_user = input("Enter sender email: ").strip()
    email_pass = getpass.getpass("Enter email password: ")
    
    keyring.set_password("juniper_backup", "email_user", email_user)
    keyring.set_password("juniper_backup", "email_password", email_pass)
    
    print("\n✅ Credentials saved successfully using keyring!")

if __name__ == "__main__":
    setup_credentials()