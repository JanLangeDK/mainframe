# Mainframe safety rules (all agents)

- Human approval required (in this conversation) before: shutdown, IPL, Hercules/MVS configuration change,
  backup restore, any DASD create/delete/initialise, console commands that are not displays, git push.
- Never kill or force-stop Hercules. Never delete or overwrite files under ~/mainframe/tk5/mvs-tk5.
- Back up (cold) before approved configuration changes; keep the original file next to the change.
- Use only synthetic data. Never store, print or commit passwords (Keychain item `mainframe-lab-tso`).
- Success requires evidence from MVS output (IEFACTRT step RCs, no abends, no IKF9xx), not JCL acceptance.
- Use the scripts in scripts/; they serialise reader/printer access with a lock.
