Mayek Fiction • Reading trial

This is a replacement decoder update for the matching Mayek Beta 3 Fiction reader. It needs the existing app and model. Keep the original installation intact.

1. Close Mayek. Copy the existing application folder to a separate test folder.
2. Verify the reader model.bin SHA-256 matches 0c2eed6bd461e4cccd0a51da137d75b9831c8c1215196908306e951fcb5d8732.
3. Replace the existing fiction.delta in the test copy with the enclosed file. Do not apply the update on top of another delta.
4. Launch the test copy and choose Fiction. The other reader modes and MayekGraph are unchanged. Return to the original copy to roll back.

Training
397 distinct source passages from eight supplied documents, including Manipur. Two additional segments were created by splitting long passages at approximate midpoints. The split alignment needs human review. The 32 distinct A Lesson for Kings passages were reserved for validation. Repeated sources were counted once. Out-of-vocabulary target pieces used the model's unknown token. The training log counts 803 such pieces among 44,046 target pieces across training and validation.
The final decoder layer was fine-tuned with AdamW for 324 updates over three epochs with a distillation term. The best validation loss selected epoch 3. This validation story cannot establish performance on unrelated documents. No new application release is included.
Validation chrF++ with MayekGraph Context increased from 46.062 to 48.658 overall and from 45.421 to 47.395 on five passages containing questions.
Of the 32 passages, 22 improved and 10 declined in chrF++. The question subset uses Fiction mode. The separate Questions reader is unchanged.
